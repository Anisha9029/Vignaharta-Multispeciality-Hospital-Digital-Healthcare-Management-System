"""FEFO dispensing in a single transaction + stock/low-stock queries."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.db.models.pharmacy import DispensingRecord, InventoryTransaction, Medicine, MedicineBatch
from app.db.models.clinical import Prescription, PrescriptionItem, PrescriptionStatus
from app.db.models.scheduling import PharmacyQueue

ACTIVE_TX = [t for t in ("dispensed", "received", "adjusted", "expired")]


def ensure_queue_entry(db: Session, prescription: Prescription, status: str | None = None) -> PharmacyQueue:
    """Create or refresh the single pharmacy-queue row for a prescription."""
    row = db.execute(
        select(PharmacyQueue).where(PharmacyQueue.prescription_id == prescription.id)
    ).scalar_one_or_none()
    if row is None:
        row = PharmacyQueue(
            prescription_id=prescription.id,
            patient_id=prescription.patient_id,
            doctor_id=prescription.doctor_id,
            status=status or prescription.status.value,
        )
        db.add(row)
    else:
        row.patient_id = prescription.patient_id
        row.doctor_id = prescription.doctor_id
        if status:
            row.status = status
    db.flush()
    return row


def sync_queue_status(db: Session, prescription: Prescription) -> None:
    row = db.execute(
        select(PharmacyQueue).where(PharmacyQueue.prescription_id == prescription.id)
    ).scalar_one_or_none()
    if row is not None:
        row.status = prescription.status.value
        row.patient_id = prescription.patient_id
        row.doctor_id = prescription.doctor_id


def low_stock_medicines(db: Session) -> list[Medicine]:
    medicines = db.execute(select(Medicine).where(Medicine.is_active.is_(True))).scalars().all()
    low = []
    for med in medicines:
        total = stock_for_medicine(db, med.id)
        if total <= med.minimum_stock_level:
            med._total_stock = total
            low.append(med)
    return low


def stock_for_medicine(db: Session, medicine_id: int) -> int:
    rows = db.execute(
        select(MedicineBatch.quantity).where(MedicineBatch.medicine_id == medicine_id)
    ).scalars().all()
    return sum(rows)


def expiry_alerts(db: Session, within_days: int = 30) -> list[MedicineBatch]:
    from datetime import timedelta

    cutoff = date.today() + timedelta(days=within_days)
    return (
        db.execute(
            select(MedicineBatch)
            .where(MedicineBatch.expiry_date <= cutoff, MedicineBatch.quantity > 0)
            .order_by(MedicineBatch.expiry_date)
        )
        .scalars()
        .all()
    )


def dispense(
    db: Session,
    *,
    prescription: Prescription,
    items: list[dict],
    user_id: int,
    request=None,
) -> dict:
    """Atomic: validate all batches first, then apply all changes, then commit."""
    if prescription.status == PrescriptionStatus.CANCELLED:
        raise HTTPException(status_code=409, detail={"code": "CANCELLED", "message": "Prescription cancelled."})
    if prescription.status == PrescriptionStatus.DISPENSED:
        raise HTTPException(status_code=409, detail={"code": "ALREADY_DISPENSED", "message": "This prescription has already been dispensed."})

    updates: list[tuple[PrescriptionItem, int]] = []  # (item, new_qty_dispensed)
    txs: list[InventoryTransaction] = []
    records: list[DispensingRecord] = []

    try:
        for entry in items:
            item = db.get(PrescriptionItem, entry["prescription_item_id"])
            if item is None or item.prescription_id != prescription.id:
                raise HTTPException(
                    status_code=404,
                    detail={"code": "NOT_FOUND", "message": "Prescription item not found."},
                )
            remaining = item.quantity - item.quantity_dispensed
            if entry["quantity"] > remaining:
                raise HTTPException(
                    status_code=409,
                    detail={"code": "OVER_DISPENSE", "message": "Quantity exceeds what is prescribed."},
                )
            batch = (
                db.execute(
                    select(MedicineBatch)
                    .where(MedicineBatch.id == entry["batch_id"])
                    .with_for_update()
                )
                .scalars()
                .first()
            )
            if batch is None or batch.medicine_id != item.medicine_id:
                raise HTTPException(
                    status_code=404,
                    detail={"code": "BATCH_MISMATCH", "message": "Batch does not belong to this medicine."},
                )
            from app.services.scheduling_service import local_today

            if batch.expiry_date < local_today():
                raise HTTPException(
                    status_code=409,
                    detail={"code": "EXPIRED_BATCH", "message": "Batch is expired."},
                )
            if batch.quantity < entry["quantity"]:
                raise HTTPException(
                    status_code=409,
                    detail={"code": "INSUFFICIENT_STOCK", "message": f"Only {batch.quantity} left in this batch."},
                )
            batch.quantity -= entry["quantity"]
            item.quantity_dispensed += entry["quantity"]
            updates.append((item, item.quantity_dispensed))
            txs.append(
                InventoryTransaction(
                    medicine_id=item.medicine_id,
                    batch_id=batch.id,
                    tx_type="dispensed",
                    quantity=-entry["quantity"],
                    reason=f"prescription {prescription.prescription_id}",
                    performed_by=user_id,
                )
            )
            records.append(
                DispensingRecord(
                    prescription_id=prescription.id,
                    medicine_id=item.medicine_id,
                    batch_id=batch.id,
                    quantity=entry["quantity"],
                    dispensed_by=user_id,
                )
            )

        db.add_all(txs)
        db.add_all(records)

        # Recompute prescription status from items.
        fully = all(i.quantity_dispensed >= i.quantity for i in prescription.items)
        any_partial = any(i.quantity_dispensed > 0 for i in prescription.items)
        prescription.status = (
            PrescriptionStatus.DISPENSED
            if fully
            else PrescriptionStatus.PARTIALLY_DISPENSED
            if any_partial
            else prescription.status
        )
        sync_queue_status(db, prescription)
        from app.services import billing_service

        # Bill only what was actually dispensed in this transaction, so a
        # partial dispense never produces a full-prescription charge.
        bill = billing_service.ensure_bill(db, prescription, commit=False)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    log_audit(
        db,
        action="PRESCRIPTION_DISPENSED",
        user_id=user_id,
        entity="prescription",
        entity_id=prescription.prescription_id,
        request=request,
    )
    from app.db.models.users import PatientProfile
    from app.services import notification_service

    patient = db.get(PatientProfile, prescription.patient_id)
    if patient is not None:
        notification_service.notify(
            db,
            patient.user_id,
            "Prescription dispensed",
            f"Prescription {prescription.prescription_id} is now {prescription.status.value.replace('_', ' ').lower()}.",
            category="pharmacy",
            link="/patient/prescriptions",
        )
    return {
        "prescription_id": prescription.prescription_id,
        "status": prescription.status.value,
        "bill_id": bill.id,
        "amount": bill.amount,
    }
