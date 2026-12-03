"""Pharmacist: dispensing queue, dispense, inventory, low-stock/expiry alerts."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.models.clinical import Prescription, PrescriptionItem, PrescriptionStatus
from app.db.models.pharmacy import InventoryTransaction, Medicine, MedicineBatch, PrescriptionBill
from app.db.models.users import Role, User
from app.db.session import get_db
from app.schemas.domain import BillPaymentRequest, DispenseRequest
from app.services import billing_service, pharmacy_service, scheduling_service
from app.services.pharmacy_service import stock_for_medicine

router = APIRouter(prefix="/pharmacy", tags=["pharmacy"])


@router.get("/medicines-list")
def medicines_list(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.DOCTOR, Role.PHARMACIST, Role.ADMIN))):
    """Minimal catalogue for prescribing (id + name only)."""
    rows = db.execute(
        select(Medicine).where(Medicine.is_active.is_(True)).order_by(Medicine.name)
    ).scalars().all()
    return [{"id": m.id, "name": m.name, "generic_name": m.generic_name} for m in rows]


@router.get("/queue")
def queue(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
    patient_id: int = None,
    doctor_id: int = None,
    status: str = None,
):
    query = select(Prescription).where(Prescription.status.in_([PrescriptionStatus.ISSUED, PrescriptionStatus.PARTIALLY_DISPENSED]))
    
    # Filter by patient
    if patient_id:
        query = query.where(Prescription.patient_id == patient_id)
    
    # Filter by doctor
    if doctor_id:
        query = query.where(Prescription.doctor_id == doctor_id)
    
    # Filter by status
    if status:
        try:
            status_enum = PrescriptionStatus(status)
            query = query.where(Prescription.status == status_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail={"code": "INVALID_STATUS", "message": "Invalid status filter."})
    
    rows = db.execute(query.order_by(Prescription.created_at)).scalars().all()
    # Backfill queue rows for prescriptions created before queue tracking;
    # every issued prescription is guaranteed exactly one queue entry.
    for prescription in rows:
        pharmacy_service.ensure_queue_entry(db, prescription)
    db.commit()
    return [
        {
            "prescription_id": p.prescription_id,
            "patient_name": p.patient.user.full_name if p.patient and p.patient.user else None,
            "doctor_name": p.doctor.user.full_name if p.doctor and p.doctor.user else None,
            "status": p.status.value,
            "created_at": p.created_at.isoformat(),
            "items": [
                {
                    "id": i.id,
                    "medicine": i.medicine.name,
                    "quantity": i.quantity,
                    "quantity_dispensed": i.quantity_dispensed,
                    "dosage": i.dosage,
                    "frequency": i.frequency,
                    "duration_days": i.duration_days,
                    "stock_available": stock_for_medicine(db, i.medicine_id),
                }
                for i in p.items
            ],
        }
        for p in rows
    ]


@router.get("/prescriptions/{prescription_id}")
def prescription_detail(
    prescription_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
):
    p = db.execute(
        select(Prescription).where(Prescription.prescription_id == prescription_id)
    ).scalar_one_or_none()
    if p is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Not found."})
    batches = []
    for item in p.items:
        for b in db.execute(
            select(MedicineBatch)
            .where(MedicineBatch.medicine_id == item.medicine_id, MedicineBatch.quantity > 0)
            .order_by(MedicineBatch.expiry_date)  # FEFO order
        ).scalars().all():
            batches.append(
                {
                    "medicine_id": item.medicine_id,
                    "medicine": item.medicine.name,
                    "batch_id": b.id,
                    "batch_no": b.batch_no,
                    "expiry_date": b.expiry_date.isoformat(),
                    "quantity": b.quantity,
                }
            )
    return {
        "prescription_id": p.prescription_id,
        "status": p.status.value,
        "items": [
            {
                "id": i.id,
                "medicine_id": i.medicine_id,
                "medicine": i.medicine.name,
                "quantity": i.quantity,
                "quantity_dispensed": i.quantity_dispensed,
            }
            for i in p.items
        ],
        "batches": batches,
    }


@router.post("/dispense")
def dispense(
    body: DispenseRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST)),
):
    first_item = db.get(PrescriptionItem, body.items[0].prescription_item_id)
    if first_item is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Item not found."})
    prescription = first_item.prescription
    result = pharmacy_service.dispense(
        db,
        prescription=prescription,
        items=[i.model_dump() for i in body.items],
        user_id=user.id,
        request=request,
    )
    return result


@router.get("/inventory")
def inventory(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN))):
    medicines = db.execute(select(Medicine).where(Medicine.is_active.is_(True))).scalars().all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "generic_name": m.generic_name,
            "category": m.category,
            "supplier": m.supplier,
            "stock": stock_for_medicine(db, m.id),
            "minimum_stock_level": m.minimum_stock_level,
            "selling_price": m.selling_price,
        }
        for m in medicines
    ]


@router.get("/alerts")
def alerts(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN))):
    low = pharmacy_service.low_stock_medicines(db)
    expiring = pharmacy_service.expiry_alerts(db, within_days=30)
    today = scheduling_service.local_today()
    return {
        "low_stock": [
            {"name": m.name, "stock": m._total_stock, "minimum_stock_level": m.minimum_stock_level}
            for m in low
        ],
        "expiring_soon": [
            {
                "medicine": b.medicine.name,
                "batch_no": b.batch_no,
                "expiry_date": b.expiry_date.isoformat(),
                "quantity": b.quantity,
            }
            for b in expiring
            if b.expiry_date >= today
        ],
        "expired": [
            {
                "medicine": b.medicine.name,
                "batch_no": b.batch_no,
                "expiry_date": b.expiry_date.isoformat(),
                "quantity": b.quantity,
            }
            for b in expiring
            if b.expiry_date < today
        ],
    }


@router.post("/receive-stock", status_code=201)
def receive_stock(body: dict, db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PHARMACIST))):
    medicine = db.get(Medicine, body.get("medicine_id")) if body.get("medicine_id") else None
    if medicine is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Medicine not found."})
    expiry = body.get("expiry_date")
    if expiry:
        expiry_date = date.fromisoformat(expiry)
    else:
        today = scheduling_service.local_today()
        expiry_date = date(today.year + 1, 12, 31)
    seq = db.query(MedicineBatch).count() + 1
    batch = MedicineBatch(
        medicine_id=medicine.id,
        batch_no=body.get("batch_no") or f"B{seq:04d}",
        quantity=int(body.get("quantity", 0)),
        expiry_date=expiry_date,
    )
    db.add(batch)
    db.flush()
    db.add(
        InventoryTransaction(
            medicine_id=medicine.id,
            batch_id=batch.id,
            tx_type="received",
            quantity=batch.quantity,
            reason="supplier delivery",
            performed_by=user.id,
        )
    )
    db.commit()
    return {"batch_id": batch.id, "quantity": batch.quantity}


@router.get("/bills")
def list_bills(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
):
    """All prescription bills (newest first), including itemized totals."""
    rows = db.execute(
        select(PrescriptionBill).order_by(PrescriptionBill.created_at.desc(), PrescriptionBill.id.desc())
    ).scalars().all()
    return [billing_service.bill_detail(db, bill) for bill in rows]


@router.get("/bills/{prescription_id}")
def get_bill(
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
):
    _, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    return billing_service.bill_detail(db, bill)


@router.get("/bills/{prescription_id}/pdf")
def bill_pdf(
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
):
    """Authenticated invoice/receipt PDF generated from stored bill rows."""
    prescription, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    from app.pdf.generator import build_bill_pdf

    content = build_bill_pdf(db, bill)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="invoice-{prescription.prescription_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.post("/bills/{prescription_id}/pay", status_code=200)
def pay_bill(
    prescription_id: str,
    request: Request,
    body: BillPaymentRequest | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PHARMACIST, Role.ADMIN)),
):
    """Record a full or partial payment once; repeated keys are idempotent."""
    _, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    return billing_service.record_payment(
        db,
        bill,
        user=user,
        amount=body.amount if body else None,
        method=body.method if body else "CASH",
        reference=body.reference if body else None,
        idempotency_key=body.idempotency_key if body else None,
        request=request,
    )

