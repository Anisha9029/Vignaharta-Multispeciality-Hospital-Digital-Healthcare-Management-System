"""Patient portal: own records, prescriptions, vitals, reports, PDF downloads."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core.rbac import assert_can_access_patient
from app.db.models.clinical import (
    CareInstruction,
    Consultation,
    Diagnosis,
    MedicalRecord,
    MedicalReport,
    NursingCareRecord,
    NursingNote,
    PatientAssignment,
    Prescription,
    Vitals,
)
from app.db.models.pharmacy import PrescriptionBill
from app.db.models.users import PatientProfile, Role, User
from app.db.session import get_db

router = APIRouter(prefix="/patients", tags=["patients"])


def _own_patient(db: Session, user: User) -> PatientProfile:
    profile = db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Profile not found."})
    return profile


@router.get("/me/profile")
def my_profile(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    return {
        "patient_id": p.id,
        "patient_ref": p.patient_id,
        "name": user.full_name,
        "email": user.email,
        "mobile": user.mobile,
        "date_of_birth": p.date_of_birth.isoformat() if p.date_of_birth else None,
        "gender": p.gender,
        "blood_group": p.blood_group,
        "address": p.address,
        "emergency_contact": p.emergency_contact,
        "allergies": p.allergies,
        "chronic_conditions": p.chronic_conditions,
    }


@router.get("/me/records")
def my_records(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    records = (
        db.execute(
            select(MedicalRecord)
            .where(MedicalRecord.patient_id == p.id, MedicalRecord.is_draft.is_(False))
            .order_by(MedicalRecord.created_at.desc())
        )
        .scalars()
        .all()
    )
    diagnoses = (
        db.execute(
            select(Diagnosis).where(Diagnosis.patient_id == p.id).order_by(Diagnosis.diagnosed_on.desc())
        )
        .scalars()
        .all()
    )
    return {
        "records": [
            {
                "date": r.created_at.date().isoformat(),
                "doctor": r.doctor.user.full_name if r.doctor and r.doctor.user else None,
                "symptoms": r.symptoms,
                "observations": r.observations,
                "advice": r.advice,
                "follow_up_date": r.follow_up_date.isoformat() if r.follow_up_date else None,
            }
            for r in records
        ],
        "diagnoses": [
            {"name": d.name, "notes": d.notes, "diagnosed_on": d.diagnosed_on.isoformat()}
            for d in diagnoses
        ],
    }


@router.get("/me/prescriptions")
def my_prescriptions(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    rows = (
        db.execute(
            select(Prescription).where(Prescription.patient_id == p.id).order_by(Prescription.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "prescription_id": rx.prescription_id,
            "status": rx.status.value,
            "date": rx.created_at.date().isoformat(),
            "doctor": rx.doctor.user.full_name if rx.doctor and rx.doctor.user else None,
            "items": [
                {
                    "medicine": i.medicine.name,
                    "dosage": i.dosage,
                    "frequency": i.frequency,
                    "duration_days": i.duration_days,
                    "quantity": i.quantity,
                    "quantity_dispensed": i.quantity_dispensed,
                    "instructions": i.instructions,
                }
                for i in rx.items
            ],
        }
        for rx in rows
    ]


@router.get("/me/prescriptions/{prescription_id}/pdf")
def my_prescription_pdf(
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    """Authenticated prescription PDF scoped to the signed-in patient."""
    from app.pdf.generator import build_prescription_pdf

    p = _own_patient(db, user)
    prescription = db.execute(
        select(Prescription).where(
            Prescription.prescription_id == prescription_id,
            Prescription.patient_id == p.id,
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Prescription not found."})
    content = build_prescription_pdf(db, prescription)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="prescription-{prescription_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/me/vitals")
def my_vitals(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    rows = (
        db.execute(
            select(Vitals).where(Vitals.patient_id == p.id).order_by(Vitals.recorded_at.desc()).limit(30)
        )
        .scalars()
        .all()
    )
    return [
        {
            "recorded_at": v.recorded_at.isoformat(),
            "temperature_c": v.temperature_c,
            "bp_systolic": v.bp_systolic,
            "bp_diastolic": v.bp_diastolic,
            "heart_rate": v.heart_rate,
            "spo2": v.spo2,
            "bmi": v.bmi,
            "blood_sugar": v.blood_sugar,
            "is_abnormal": v.is_abnormal,
        }
        for v in rows
    ]


@router.get("/me/reports")
def my_reports(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    from app.services import report_service

    rows = report_service.list_reports(db, p.id)
    for row in rows:
        row["download_url"] = f"/patients/me/reports/{row['report_id']}/download"
    return rows


@router.get("/me/reports/{report_id}/download")
def download_my_report(
    report_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    """Authenticated download scoped to the signed-in patient."""
    from app.services import report_service

    return report_service.download_response(db, report_id, user, request)


@router.get("/me/documents")
def my_documents(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    """List generated documents backed by real clinical rows."""
    p = _own_patient(db, user)
    latest_record = db.execute(
        select(MedicalRecord)
        .where(MedicalRecord.patient_id == p.id)
        .order_by(MedicalRecord.created_at.desc())
    ).scalars().first()
    documents = [
        {
            "type": "MEDICAL_SUMMARY",
            "title": "Medical summary",
            "date": latest_record.created_at.date().isoformat() if latest_record else None,
            "url": f"/patients/{p.id}/records-pdf",
        }
    ]
    prescriptions = db.execute(
        select(Prescription)
        .where(Prescription.patient_id == p.id)
        .order_by(Prescription.created_at.desc())
    ).scalars().all()
    for rx in prescriptions:
        documents.append(
            {
                "type": "PRESCRIPTION",
                "title": f"Prescription {rx.prescription_id}",
                "date": rx.created_at.date().isoformat(),
                "url": f"/patients/{p.id}/prescriptions/{rx.prescription_id}/pdf",
            }
        )
    bills = db.execute(
        select(PrescriptionBill)
        .join(Prescription, PrescriptionBill.prescription_id == Prescription.id)
        .where(Prescription.patient_id == p.id)
        .order_by(PrescriptionBill.created_at.desc())
    ).scalars().all()
    for bill in bills:
        rx = bill.prescription
        documents.append(
            {
                "type": "INVOICE",
                "title": f"Invoice {bill.invoice_no or bill.id}",
                "date": bill.created_at.date().isoformat() if bill.created_at else None,
                "url": f"/patients/{p.id}/bills/{rx.prescription_id}/pdf",
            }
        )
    return documents


@router.get("/me/bills")
def my_bills(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    from app.services import billing_service

    return billing_service.patient_bills(db, p.id)


@router.get("/me/bills/{prescription_id}")
def my_bill(
    prescription_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    from app.services import billing_service

    p = _own_patient(db, user)
    prescription, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    if prescription.patient_id != p.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Bill not found."})
    return billing_service.bill_detail(db, bill)


@router.get("/me/bills/{prescription_id}/pdf")
def my_bill_pdf(
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    from app.pdf.generator import build_bill_pdf
    from app.services import billing_service

    p = _own_patient(db, user)
    prescription, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    if prescription.patient_id != p.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Bill not found."})
    content = build_bill_pdf(db, bill)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="invoice-{prescription_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/me/care-instructions")
def my_care_instructions(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    rows = (
        db.execute(
            select(CareInstruction).where(CareInstruction.patient_id == p.id).order_by(CareInstruction.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": i.id,
            "instruction": i.instruction,
            "is_done": i.is_done,
            "from_doctor": i.doctor.user.full_name if i.doctor and i.doctor.user else None,
        }
        for i in rows
    ]


@router.get("/me/nurse-assignment")
def my_nurse_assignment(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    from app.db.models.clinical import PatientAssignment
    row = db.execute(
        select(PatientAssignment)
        .where(PatientAssignment.patient_id == p.id, PatientAssignment.status == "Active")
        .order_by(PatientAssignment.assigned_at.desc())
    ).scalars().first()
    if row is None:
        return None
    return {
        "id": row.id,
        "nurse_name": row.nurse.user.full_name if row.nurse and row.nurse.user else None,
        "nurse_ref": row.nurse.nurse_id if row.nurse else None,
        "assignment_date": row.assignment_date.isoformat() if row.assignment_date else None,
        "start_time": row.start_time,
        "end_time": row.end_time,
        "shift": row.shift,
        "status": row.status,
        "notes": row.notes,
        "assigned_at": row.assigned_at.isoformat(),
    }


@router.get("/me/medical-history")
def my_medical_history(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    """One consolidated, patient-scoped medical history for the signed-in patient."""
    p = _own_patient(db, user)
    from app.routers.consultation import _summary_payload

    payload = _summary_payload(db, p.id)
    # Rewrite report links to the patient-scoped authenticated route.
    for report in payload.get("reports", []):
        report["download_url"] = f"/patients/me/reports/{report['report_id']}/download"
    payload["nursing_notes"] = [
        {
            "id": n.id,
            "note": n.note,
            "nurse_name": n.nurse.user.full_name if n.nurse and n.nurse.user else None,
            "created_at": n.created_at.isoformat(),
        }
        for n in db.execute(
            select(NursingNote)
            .where(NursingNote.patient_id == p.id)
            .order_by(NursingNote.created_at.desc())
        ).scalars().all()
    ]
    payload["care_records"] = [
        {
            "id": c.id,
            "care_details": c.care_details,
            "notes": c.notes,
            "status": c.status,
            "nurse_name": c.nurse.user.full_name if c.nurse and c.nurse.user else None,
            "created_at": c.created_at.isoformat(),
            "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        }
        for c in db.execute(
            select(NursingCareRecord)
            .where(NursingCareRecord.patient_id == p.id)
            .order_by(NursingCareRecord.created_at.desc())
        ).scalars().all()
    ]
    payload["patient_ref"] = p.patient_id
    return payload


@router.get("/me/medical-history/pdf")
def my_medical_history_pdf(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    """Authenticated, patient-scoped full medical history PDF."""
    from app.pdf.generator import build_medical_history_pdf

    p = _own_patient(db, user)
    content = build_medical_history_pdf(db, p.id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'inline; filename="medical-history.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/me/consultations/{consultation_id}/pdf")
def my_consultation_pdf(
    consultation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    from app.pdf.generator import build_consultation_pdf

    p = _own_patient(db, user)
    consultation = db.execute(
        select(Consultation).where(
            Consultation.id == consultation_id, Consultation.patient_id == p.id
        )
    ).scalar_one_or_none()
    if consultation is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Consultation not found."})
    content = build_consultation_pdf(db, consultation)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="consultation-{consultation_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/me/nursing-updates")
def my_nursing_updates(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.PATIENT))):
    p = _own_patient(db, user)
    notes = db.execute(
        select(NursingNote)
        .where(NursingNote.patient_id == p.id)
        .order_by(NursingNote.created_at.desc())
    ).scalars().all()
    care = db.execute(
        select(NursingCareRecord)
        .where(NursingCareRecord.patient_id == p.id)
        .order_by(NursingCareRecord.created_at.desc())
    ).scalars().all()
    return {
        "notes": [
            {
                "id": n.id,
                "note": n.note,
                "nurse_name": n.nurse.user.full_name if n.nurse and n.nurse.user else None,
                "created_at": n.created_at.isoformat(),
            }
            for n in notes
        ],
        "care_records": [
            {
                "id": c.id,
                "care_details": c.care_details,
                "status": c.status,
                "created_at": c.created_at.isoformat(),
                "completed_at": c.completed_at.isoformat() if c.completed_at else None,
            }
            for c in care
        ],
    }


@router.get("/{patient_id}/records-pdf")
def records_pdf(
    patient_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Auth-scoped PDF of a patient's medical summary."""
    assert_can_access_patient(db, user, patient_id)
    from app.pdf.generator import build_records_pdf

    content = build_records_pdf(db, patient_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="records-{patient_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/{patient_id}/prescriptions/{prescription_id}/pdf")
def prescription_pdf(
    patient_id: int,
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Authorized PDF for one real prescription."""
    assert_can_access_patient(db, user, patient_id)
    prescription = db.execute(
        select(Prescription).where(
            Prescription.prescription_id == prescription_id,
            Prescription.patient_id == patient_id,
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Prescription not found."})
    from app.pdf.generator import build_prescription_pdf

    content = build_prescription_pdf(db, prescription)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="prescription-{prescription_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/{patient_id}/bills/{prescription_id}/pdf")
def patient_bill_pdf(
    patient_id: int,
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Authorized invoice PDF for a patient's own bill."""
    assert_can_access_patient(db, user, patient_id)
    from app.services import billing_service
    from app.pdf.generator import build_bill_pdf

    prescription, bill = billing_service.get_bill_for_prescription(db, prescription_id)
    if prescription.patient_id != patient_id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Bill not found."})
    content = build_bill_pdf(db, bill)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="invoice-{prescription_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )

