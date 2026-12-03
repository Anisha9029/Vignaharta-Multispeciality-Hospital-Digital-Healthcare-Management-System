"""Itemized prescription billing with Decimal arithmetic and payment history.

All line totals and payments are calculated with ``Decimal`` before being
persisted. The legacy aggregate columns remain for backwards compatibility but
are always rewritten from the line items/payment history when this service
touches a bill.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.db.models.clinical import Prescription
from app.db.models.pharmacy import (
    BillItem,
    BillPayment,
    DispensingRecord,
    Medicine,
    MedicineBatch,
    PaymentStatus,
    PrescriptionBill,
)
from app.db.models.users import User

CENT = Decimal("0.01")
ALLOWED_METHODS = {"CASH", "CARD", "UPI", "INSURANCE", "OTHER"}


def money(value) -> Decimal:
    """Convert any stored numeric representation to a 2-place Decimal."""
    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value if value is not None else 0))
        except (InvalidOperation, TypeError, ValueError):
            result = Decimal("0")
    return result.quantize(CENT, rounding=ROUND_HALF_UP)


def _float(value: Decimal) -> float:
    return float(value.quantize(CENT, rounding=ROUND_HALF_UP))


def _invoice_no(bill: PrescriptionBill) -> str:
    if not bill.invoice_no:
        bill.invoice_no = f"INV-{datetime.now():%Y%m%d}-{bill.id:06d}"
    return bill.invoice_no


def get_bill(db: Session, bill_id: int) -> PrescriptionBill:
    bill = db.get(PrescriptionBill, bill_id)
    if bill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Bill not found."},
        )
    return bill


def get_bill_for_prescription(
    db: Session, prescription_id: str
) -> tuple[Prescription, PrescriptionBill]:
    prescription = db.execute(
        select(Prescription).where(
            Prescription.prescription_id == prescription_id
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Prescription not found."},
        )
    bill = db.execute(
        select(PrescriptionBill).where(
            PrescriptionBill.prescription_id == prescription.id
        )
    ).scalar_one_or_none()
    if bill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Bill not found."},
        )
    return prescription, bill


def ensure_bill(
    db: Session, prescription: Prescription, *, commit: bool = False
) -> PrescriptionBill:
    """Create/refresh a bill from actual dispensing records (never assumptions)."""
    # The caller may have pending dispensing records in a session with
    # autoflush disabled; flush them before deciding which lines are new.
    db.flush()
    bill = db.execute(
        select(PrescriptionBill).where(
            PrescriptionBill.prescription_id == prescription.id
        )
    ).scalar_one_or_none()
    if bill is None:
        bill = PrescriptionBill(
            prescription_id=prescription.id,
            amount=money(0),
            paid_amount=money(0),
            status=PaymentStatus.UNPAID.value,
        )
        db.add(bill)
        db.flush()
    _invoice_no(bill)

    billed_dispensing_ids = {
        int(row[0])
        for row in db.execute(
            select(BillItem.dispensing_record_id).where(
                BillItem.bill_id == bill.id,
                BillItem.dispensing_record_id.is_not(None),
            )
        ).all()
    }
    records = db.execute(
        select(DispensingRecord)
        .where(DispensingRecord.prescription_id == prescription.id)
        .order_by(DispensingRecord.id)
    ).scalars().all()
    for record in records:
        if record.id in billed_dispensing_ids:
            continue
        medicine = db.get(Medicine, record.medicine_id)
        batch = db.get(MedicineBatch, record.batch_id)
        unit_price = money(medicine.selling_price if medicine else 0)
        qty = int(record.quantity or 0)
        db.add(
            BillItem(
                bill_id=bill.id,
                item_type="MEDICINE",
                description=(
                    f"{medicine.name if medicine else 'Medicine'} "
                    f"(batch {batch.batch_no if batch else '-'})"
                )[:255],
                quantity=qty,
                unit_price=unit_price,
                subtotal=money(unit_price * qty),
                dispensing_record_id=record.id,
            )
        )

    fee = money(settings.consultation_fee)
    if fee > 0:
        has_fee = db.execute(
            select(BillItem.id).where(
                BillItem.bill_id == bill.id,
                BillItem.item_type == "CONSULTATION",
            )
        ).first()
        if has_fee is None:
            db.add(
                BillItem(
                    bill_id=bill.id,
                    item_type="CONSULTATION",
                    description="Consultation fee",
                    quantity=1,
                    unit_price=fee,
                    subtotal=fee,
                )
            )

    _recompute_totals(db, bill)
    if commit:
        db.commit()
        db.refresh(bill)
    else:
        db.flush()
    return bill


def _recompute_totals(db: Session, bill: PrescriptionBill) -> None:
    subtotals = db.execute(
        select(BillItem.subtotal).where(BillItem.bill_id == bill.id)
    ).scalars().all()
    total = sum((money(value) for value in subtotals), Decimal("0"))
    paid = sum(
        (money(value) for value in db.execute(
            select(BillPayment.amount).where(BillPayment.bill_id == bill.id)
        ).scalars().all()),
        Decimal("0"),
    )
    bill.amount = _float(total)
    bill.paid_amount = _float(paid)
    if paid >= total and total > 0:
        bill.status = PaymentStatus.PAID.value
        if bill.paid_at is None:
            bill.paid_at = datetime.now()
    elif paid > 0:
        bill.status = PaymentStatus.PARTIALLY_PAID.value
        bill.paid_at = None
    else:
        bill.status = PaymentStatus.UNPAID.value
        bill.paid_at = None


def bill_detail(db: Session, bill: PrescriptionBill) -> dict:
    _recompute_totals(db, bill)
    prescription = bill.prescription
    items = db.execute(
        select(BillItem).where(BillItem.bill_id == bill.id).order_by(BillItem.id)
    ).scalars().all()
    payments = db.execute(
        select(BillPayment).where(BillPayment.bill_id == bill.id).order_by(BillPayment.id)
    ).scalars().all()
    total = money(bill.amount)
    paid = money(bill.paid_amount)
    return {
        "bill_id": bill.id,
        "invoice_no": _invoice_no(bill),
        "prescription_id": prescription.prescription_id if prescription else None,
        "patient_id": prescription.patient_id if prescription else None,
        "patient_name": (
            prescription.patient.user.full_name
            if prescription and prescription.patient and prescription.patient.user
            else None
        ),
        "doctor_name": (
            prescription.doctor.user.full_name
            if prescription and prescription.doctor and prescription.doctor.user
            else None
        ),
        "amount": _float(total),
        "paid_amount": _float(paid),
        "balance": _float(max(total - paid, Decimal("0"))),
        "status": PaymentStatus(bill.status).value,
        "payment_method": bill.payment_method,
        "created_at": bill.created_at.isoformat() if bill.created_at else None,
        "paid_at": bill.paid_at.isoformat() if bill.paid_at else None,
        "items": [
            {
                "id": item.id,
                "item_type": item.item_type,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": _float(money(item.unit_price)),
                "subtotal": _float(money(item.subtotal)),
            }
            for item in items
        ],
        "payments": [
            {
                "id": payment.id,
                "amount": _float(money(payment.amount)),
                "method": payment.method,
                "reference": payment.reference,
                "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
            }
            for payment in payments
        ],
    }


def patient_bills(db: Session, patient_id: int) -> list[dict]:
    bills = db.execute(
        select(PrescriptionBill)
        .join(Prescription, PrescriptionBill.prescription_id == Prescription.id)
        .where(Prescription.patient_id == patient_id)
        .order_by(PrescriptionBill.created_at.desc(), PrescriptionBill.id.desc())
    ).scalars().all()
    return [bill_detail(db, bill) for bill in bills]


def record_payment(
    db: Session,
    bill: PrescriptionBill,
    *,
    user: User,
    amount: Decimal | None = None,
    method: str = "CASH",
    reference: str | None = None,
    idempotency_key: str | None = None,
    request=None,
) -> dict:
    """Append a payment once; repeated idempotency keys return the same bill."""
    method = (method or "CASH").strip().upper()[:24]
    if method not in ALLOWED_METHODS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_METHOD",
                "message": "Payment method must be CASH, CARD, UPI, INSURANCE or OTHER.",
            },
        )

    if idempotency_key:
        existing = db.execute(
            select(BillPayment).where(
                BillPayment.idempotency_key == idempotency_key[:80]
            )
        ).scalar_one_or_none()
        if existing is not None:
            if existing.bill_id != bill.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "IDEMPOTENCY_CONFLICT",
                        "message": "This payment key belongs to another bill.",
                    },
                )
            return bill_detail(db, bill)

    detail = bill_detail(db, bill)
    balance = money(detail["balance"])
    payment_amount = money(amount) if amount is not None else balance
    if payment_amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ALREADY_PAID", "message": "Bill already paid."},
        )
    if payment_amount > balance:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "OVERPAYMENT",
                "message": f"Only {balance} is outstanding on this bill.",
            },
        )

    db.add(
        BillPayment(
            bill_id=bill.id,
            amount=payment_amount,
            method=method,
            reference=(reference or "").strip()[:80] or None,
            idempotency_key=idempotency_key[:80] if idempotency_key else None,
            paid_by_user_id=user.id,
            paid_at=datetime.now(),
        )
    )
    bill.payment_method = method
    db.flush()
    _recompute_totals(db, bill)
    db.commit()
    db.refresh(bill)

    log_audit(
        db,
        action="BILL_PAYMENT_RECORDED",
        user_id=user.id,
        user_role=user.role.value if hasattr(user.role, "value") else str(user.role),
        entity="prescription_bill",
        entity_id=bill.id,
        detail=f"{method} {payment_amount}",
        request=request,
    )
    return bill_detail(db, bill)
