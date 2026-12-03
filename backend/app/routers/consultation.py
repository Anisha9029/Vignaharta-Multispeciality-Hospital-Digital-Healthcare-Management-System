"""Doctor consultation workflow: records, diagnoses, prescriptions, nurse care.

Every write is scoped to the signed-in doctor's own appointment and every
read uses object-level patient authorization. The consultation and legacy
medical-record tables are updated together so patient history stays coherent.
"""
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_current_user, require_roles
from app.core.ids import new_id
from app.core.rbac import assert_can_access_patient
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    CareInstruction,
    Consultation,
    ConsultationDiagnosis,
    Diagnosis,
    MedicalRecord,
    MedicalReport,
    NursingCareRecord,
    NursingNote,
    PatientAssignment,
    Prescription,
    PrescriptionItem,
    PrescriptionStatus,
    Vitals,
)
from app.db.models.pharmacy import PrescriptionBill
from app.db.models.users import NurseProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.schemas.domain import (
    AssignNurseRequest,
    ConsultationRequest,
    NurseAssignmentCreate,
    NurseAssignmentUpdate,
    PrescriptionCreate,
)
from app.services import notification_service, pharmacy_service, scheduling_service

router = APIRouter(prefix="/consultation", tags=["consultation"])

TERMINAL_STATUSES = {
    AppointmentStatus.CANCELLED,
    AppointmentStatus.NO_SHOW,
    AppointmentStatus.RESCHEDULED,
    AppointmentStatus.COMPLETED,
}


def _doctor_id(user: User) -> int:
    if user.role != Role.DOCTOR or user.doctor is None:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Doctor profile required."})
    return user.doctor.id


def _owned_appointment(db: Session, appointment_id: str, user: User) -> Appointment:
    appt = db.execute(
        select(Appointment).where(Appointment.appointment_id == appointment_id)
    ).scalar_one_or_none()
    if appt is None or appt.doctor_id != _doctor_id(user):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    return appt


def _timeline(db: Session, patient_id: int) -> list[dict[str, Any]]:
    """One chronological history assembled only from real DB rows."""
    entries: list[dict[str, Any]] = []

    for row in db.execute(
        select(MedicalRecord).where(MedicalRecord.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "CONSULTATION_RECORD",
            "title": "Consultation record",
            "summary": row.symptoms or row.observations or row.doctor_notes,
            "source_id": f"record-{row.id}",
        })

    for row in db.execute(
        select(Consultation).where(Consultation.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "CONSULTATION",
            "title": f"Consultation ({row.status})",
            "summary": row.chief_complaint or row.diagnosis or row.treatment_plan,
            "source_id": f"consultation-{row.id}",
        })

    for row in db.execute(
        select(Diagnosis).where(Diagnosis.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": datetime.combine(row.diagnosed_on, datetime.min.time()),
            "type": "DIAGNOSIS",
            "title": row.name,
            "summary": row.notes,
            "source_id": f"diagnosis-{row.id}",
        })

    for row in db.execute(
        select(Prescription).where(Prescription.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "PRESCRIPTION",
            "title": row.prescription_id,
            "summary": ", ".join(
                item.medicine.name for item in row.items if item.medicine
            ) or None,
            "source_id": f"prescription-{row.id}",
        })

    for row in db.execute(
        select(Vitals).where(Vitals.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.recorded_at,
            "type": "VITALS",
            "title": "Vitals recorded",
            "summary": (
                f"Temp {row.temperature_c} C, BP {row.bp_systolic}/{row.bp_diastolic}, "
                f"HR {row.heart_rate}, SpO2 {row.spo2}%"
            ),
            "source_id": f"vitals-{row.id}",
        })

    for row in db.execute(
        select(MedicalReport).where(MedicalReport.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": datetime.combine(row.report_date, datetime.min.time()),
            "type": "MEDICAL_REPORT",
            "title": row.title,
            "summary": row.report_type,
            "source_id": f"report-{row.id}",
        })

    for row in db.execute(
        select(PrescriptionBill)
        .join(Prescription, PrescriptionBill.prescription_id == Prescription.id)
        .where(Prescription.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "BILL",
            "title": f"Bill {row.invoice_no or row.id}",
            "summary": f"Amount {row.amount}, status {row.status}",
            "source_id": f"bill-{row.id}",
        })

    for row in db.execute(
        select(NursingNote).where(NursingNote.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "NURSING_NOTE",
            "title": "Nursing update",
            "summary": row.note,
            "source_id": f"nursing-note-{row.id}",
        })

    for row in db.execute(
        select(NursingCareRecord).where(NursingCareRecord.patient_id == patient_id)
    ).scalars().all():
        entries.append({
            "date": row.created_at,
            "type": "NURSING_CARE",
            "title": f"Nursing care ({row.status})",
            "summary": row.care_details,
            "source_id": f"nursing-care-{row.id}",
        })

    entries.sort(key=lambda item: item["date"], reverse=True)
    for entry in entries:
        entry["date"] = entry["date"].isoformat()
    return entries


def _summary_payload(db: Session, patient_id: int) -> dict:
    profile = db.get(PatientProfile, patient_id)
    records = db.execute(
        select(MedicalRecord)
        .where(MedicalRecord.patient_id == patient_id)
        .order_by(MedicalRecord.created_at.desc())
    ).scalars().all()
    vitals = db.execute(
        select(Vitals)
        .where(Vitals.patient_id == patient_id)
        .order_by(Vitals.recorded_at.desc())
        .limit(20)
    ).scalars().all()
    prescriptions = db.execute(
        select(Prescription)
        .where(Prescription.patient_id == patient_id)
        .order_by(Prescription.created_at.desc())
    ).scalars().all()
    diagnoses = db.execute(
        select(Diagnosis)
        .where(Diagnosis.patient_id == patient_id)
        .order_by(Diagnosis.diagnosed_on.desc())
    ).scalars().all()
    reports = db.execute(
        select(MedicalReport)
        .where(MedicalReport.patient_id == patient_id)
        .order_by(MedicalReport.report_date.desc())
    ).scalars().all()
    consultations = db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc())
    ).scalars().all()
    nursing_notes = db.execute(
        select(NursingNote)
        .where(NursingNote.patient_id == patient_id)
        .order_by(NursingNote.created_at.desc())
    ).scalars().all()
    care_records = db.execute(
        select(NursingCareRecord)
        .where(NursingCareRecord.patient_id == patient_id)
        .order_by(NursingCareRecord.created_at.desc())
    ).scalars().all()
    return {
        "patient": {
            "id": patient_id,
            "patient_id": profile.patient_id if profile else None,
            "name": profile.user.full_name if profile and profile.user else None,
            "blood_group": profile.blood_group if profile else None,
            "allergies": profile.allergies if profile else None,
            "chronic_conditions": profile.chronic_conditions if profile else None,
        },
        "records": [
            {
                "id": r.id,
                "symptoms": r.symptoms,
                "observations": r.observations,
                "doctor_notes": r.doctor_notes,
                "advice": r.advice,
                "is_draft": r.is_draft,
                "created_at": r.created_at.isoformat(),
            }
            for r in records
        ],
        "vitals": [
            {
                "recorded_at": v.recorded_at.isoformat(),
                "temperature_c": v.temperature_c,
                "bp_systolic": v.bp_systolic,
                "bp_diastolic": v.bp_diastolic,
                "heart_rate": v.heart_rate,
                "spo2": v.spo2,
                "bmi": v.bmi,
                "is_abnormal": v.is_abnormal,
            }
            for v in vitals
        ],
        "prescriptions": [
            {
                "prescription_id": p.prescription_id,
                "status": p.status.value,
                "created_at": p.created_at.isoformat(),
                "items": [
                    {
                        "medicine": i.medicine.name,
                        "dosage": i.dosage,
                        "frequency": i.frequency,
                        "duration_days": i.duration_days,
                        "quantity": i.quantity,
                        "quantity_dispensed": i.quantity_dispensed,
                    }
                    for i in p.items
                ],
            }
            for p in prescriptions
        ],
        "diagnoses": [
            {"name": d.name, "notes": d.notes, "diagnosed_on": d.diagnosed_on.isoformat()}
            for d in diagnoses
        ],
        "reports": [
            {
                "report_id": r.report_id,
                "title": r.title,
                "report_type": r.report_type,
                "report_date": r.report_date.isoformat(),
                "description": r.description,
                "original_filename": r.original_filename,
                "consultation_id": r.consultation_id,
                "download_url": f"/reports/{r.report_id}/download",
            }
            for r in reports
        ],
        "consultations": [
            {
                "consultation_id": c.id,
                "appointment_id": c.appointment_id,
                "status": c.status,
                "chief_complaint": c.chief_complaint,
                "symptoms": c.symptoms,
                "symptom_duration": c.symptom_duration,
                "observations": c.observations,
                "diagnosis": c.diagnosis,
                "advice": c.advice or c.treatment_plan,
                "doctor_notes": c.doctor_notes,
                "follow_up_date": c.follow_up_date.isoformat() if c.follow_up_date else None,
                "prescription_id": c.prescription_id,
                "status_note": c.status,
                "amended_at": c.amended_at.isoformat() if c.amended_at else None,
                "amendment_reason": c.amendment_reason,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
                "diagnoses": [d.name for d in c.diagnoses],
            }
            for c in consultations
        ],
        "nursing_notes": [
            {
                "id": n.id,
                "note": n.note,
                "nurse_id": n.nurse_id,
                "nurse_name": n.nurse.user.full_name if n.nurse and n.nurse.user else None,
                "created_at": n.created_at.isoformat(),
            }
            for n in nursing_notes
        ],
        "care_records": [
            {
                "id": c.id,
                "care_details": c.care_details,
                "notes": c.notes,
                "status": c.status,
                "nurse_id": c.nurse_id,
                "nurse_name": c.nurse.user.full_name if c.nurse and c.nurse.user else None,
                "created_at": c.created_at.isoformat(),
                "completed_at": c.completed_at.isoformat() if c.completed_at else None,
            }
            for c in care_records
        ],
        "care_summary": {
            "pending": sum(1 for c in care_records if c.status == "PENDING"),
            "completed": sum(1 for c in care_records if c.status == "COMPLETED"),
        },
        "timeline": _timeline(db, patient_id),
    }


@router.get("/patients/{patient_id}/summary")
def patient_summary(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    assert_can_access_patient(db, user, patient_id)
    return _summary_payload(db, patient_id)


@router.get("/appointments/{appointment_id}/summary")
def appointment_summary(
    appointment_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    appt = _owned_appointment(db, appointment_id, user)
    payload = _summary_payload(db, appt.patient_id)
    payload["appointment_id"] = appt.appointment_id
    payload["appointment_status"] = appt.status.value
    return payload


@router.get("/patients/{patient_id}/consultations/{consultation_id}/pdf")
def consultation_pdf(
    patient_id: int,
    consultation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Role-appropriate consultation PDF with object-level authorization."""
    assert_can_access_patient(db, user, patient_id)
    consultation = db.execute(
        select(Consultation).where(
            Consultation.id == consultation_id, Consultation.patient_id == patient_id
        )
    ).scalar_one_or_none()
    if consultation is None:
        raise HTTPException(
            status_code=404, detail={"code": "NOT_FOUND", "message": "Consultation not found."}
        )
    from app.pdf.generator import build_consultation_pdf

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


def _upsert_consultation(
    db: Session, appt: Appointment, doctor_id: int, body: ConsultationRequest
) -> Consultation:
    consultation = db.execute(
        select(Consultation).where(Consultation.appointment_id == appt.appointment_id)
    ).scalar_one_or_none()
    if consultation is None:
        consultation = Consultation(
            appointment_id=appt.appointment_id,
            patient_id=appt.patient_id,
            doctor_id=doctor_id,
        )
        db.add(consultation)
        db.flush()
    elif body.complete and consultation.status == "complete":
        if not body.amend:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "DUPLICATE",
                    "message": "Consultation already completed. Use an audited amendment to correct it.",
                },
            )
        if not (body.amendment_reason or "").strip():
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "AMENDMENT_REASON_REQUIRED",
                    "message": "A reason is required to amend a completed consultation.",
                },
            )
        consultation.amended_at = scheduling_service.local_now()
        consultation.amendment_reason = body.amendment_reason

    consultation.chief_complaint = body.symptoms
    consultation.symptoms = body.symptoms
    consultation.symptom_duration = body.symptom_duration
    consultation.observations = body.observations
    consultation.treatment_plan = body.advice
    consultation.advice = body.advice
    consultation.doctor_notes = body.doctor_notes
    consultation.follow_up_date = body.follow_up_date
    consultation.status = "complete" if body.complete else "draft"
    consultation.diagnosis = ", ".join(d.name for d in body.diagnoses) or None

    existing_diagnoses = {d.name: d for d in consultation.diagnoses}
    for item in body.diagnoses:
        current = existing_diagnoses.get(item.name)
        if current is None:
            db.add(ConsultationDiagnosis(consultation_id=consultation.id, name=item.name, notes=item.notes))
        else:
            current.notes = item.notes
    return consultation


def _save_medical_record(
    db: Session, appt: Appointment, doctor_id: int, body: ConsultationRequest
) -> MedicalRecord:
    record = db.execute(
        select(MedicalRecord).where(MedicalRecord.appointment_id == appt.id)
    ).scalar_one_or_none()
    if record is None:
        record = MedicalRecord(patient_id=appt.patient_id, appointment_id=appt.id, doctor_id=doctor_id)
        db.add(record)
        db.flush()
    record.symptoms = body.symptoms
    record.observations = body.observations
    record.doctor_notes = body.doctor_notes
    record.advice = body.advice
    record.follow_up_date = body.follow_up_date
    record.is_draft = not body.complete
    return record


def _save_prescription(
    db: Session,
    appt: Appointment,
    doctor_id: int,
    body: ConsultationRequest,
    consultation: Consultation,
    record: MedicalRecord,
) -> Prescription | None:
    if not body.complete or not body.prescription_items:
        return None
    existing = db.execute(
        select(Prescription).where(Prescription.appointment_id == appt.id)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail={"code": "DUPLICATE", "message": "A prescription already exists for this appointment."},
        )
    prescription_id = new_id(db, "prescription")
    prescription = Prescription(
        prescription_id=prescription_id,
        patient_id=appt.patient_id,
        doctor_id=doctor_id,
        appointment_id=appt.id,
        record_id=record.id,
        status=PrescriptionStatus.ISSUED,
    )
    db.add(prescription)
    db.flush()
    for item in body.prescription_items:
        db.add(
            PrescriptionItem(
                prescription_id=prescription.id,
                medicine_id=item.medicine_id,
                dosage=item.dosage,
                frequency=item.frequency,
                duration_days=item.duration_days,
                quantity=item.quantity,
                instructions=item.instructions,
            )
        )
    consultation.prescription_id = prescription_id
    pharmacy_service.ensure_queue_entry(db, prescription)
    return prescription


def _save_consultation(
    db: Session,
    appt: Appointment,
    user: User,
    body: ConsultationRequest,
    request: Request,
) -> dict:
    if appt.status in TERMINAL_STATUSES and not (
        body.amend and appt.status == AppointmentStatus.COMPLETED
    ):
        raise HTTPException(
            status_code=409,
            detail={"code": "INVALID_STATE", "message": "Consultation is closed for this appointment."},
        )
    doctor_id = _doctor_id(user)
    assert_can_access_patient(db, user, appt.patient_id)

    try:
        consultation = _upsert_consultation(db, appt, doctor_id, body)
        record = _save_medical_record(db, appt, doctor_id, body)
        prescription = _save_prescription(db, appt, doctor_id, body, consultation, record)

        if body.complete:
            # Only insert diagnoses that are not already linked to this record so
            # a retried completion can never duplicate clinical history.
            existing_names = {
                row.name
                for row in db.execute(
                    select(Diagnosis).where(Diagnosis.record_id == record.id)
                ).scalars().all()
            }
            for item in body.diagnoses:
                if item.name in existing_names:
                    continue
                db.add(
                    Diagnosis(
                        patient_id=appt.patient_id,
                        record_id=record.id,
                        doctor_id=doctor_id,
                        name=item.name,
                        notes=item.notes,
                        diagnosed_on=item.diagnosed_on or scheduling_service.local_today(),
                    )
                )
                existing_names.add(item.name)
            appt.status = AppointmentStatus.COMPLETED
            appt.completed_at = scheduling_service.local_now()

        # Attach already-uploaded reports to this encounter (ownership checked).
        for report_id in body.attachment_report_ids:
            report = db.execute(
                select(MedicalReport).where(
                    MedicalReport.report_id == report_id,
                    MedicalReport.patient_id == appt.patient_id,
                )
            ).scalar_one_or_none()
            if report is not None:
                report.consultation_id = consultation.id
                if report.doctor_id is None:
                    report.doctor_id = doctor_id

        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    db.refresh(consultation)
    if prescription is not None:
        patient = db.get(PatientProfile, appt.patient_id)
        if patient is not None:
            notification_service.notify(
                db,
                patient.user_id,
                "Prescription ready",
                f"Your prescription {prescription.prescription_id} is ready for pickup.",
                category="pharmacy",
                dedupe_key=f"prescription:{prescription.prescription_id}:ready",
            )
    log_audit(
        db,
        action="CONSULTATION_AMENDED" if body.amend else "CONSULTATION_SAVED",
        user_id=user.id,
        user_role=user.role.value,
        entity="appointment",
        entity_id=appt.appointment_id,
        detail=(
            f"amend:{body.amendment_reason}" if body.amend else ("complete" if body.complete else "draft")
        )[:255],
        request=request,
    )
    return {
        "consultation_id": consultation.id,
        "status": consultation.status,
        "prescription_id": prescription.prescription_id if prescription else None,
    }


@router.post("/appointments/{appointment_id}/notes")
def save_consultation_notes(
    appointment_id: str,
    body: ConsultationRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    appt = _owned_appointment(db, appointment_id, user)
    return _save_consultation(db, appt, user, body, request)


@router.get("/nurses")
def list_nurses_for_assignment(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.ADMIN)),
):
    """Active nurses available for doctor/patient assignment dropdowns."""
    rows = db.execute(
        select(NurseProfile, User)
        .join(User, NurseProfile.user_id == User.id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    return [
        {
            "id": profile.id,
            "nurse_id": profile.nurse_id,
            "full_name": account.full_name,
            "username": account.username,
            "ward": profile.ward,
            "shift": profile.shift,
            "is_active": account.is_active,
        }
        for profile, account in rows
    ]


@router.post("/appointments/{appointment_id}/assign-nurse")
def assign_nurse(
    appointment_id: str,
    body: AssignNurseRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Doctor assigns a schedule-eligible nurse to this appointment's patient."""
    from app.services import nurse_service

    appt = _owned_appointment(db, appointment_id, user)
    data = NurseAssignmentCreate(
        patient_id=appt.patient_id,
        nurse_id=body.nurse_id,
        appointment_id=appt.id,
        assignment_date=body.assignment_date or appt.slot_start.date(),
        start_time=body.start_time,
        end_time=body.end_time,
        shift=body.shift,
        notes=body.notes,
    )
    row = nurse_service.create_assignment(db, data, user)
    log_audit(
        db,
        action="NURSE_ASSIGNED",
        user_id=user.id,
        user_role=user.role.value,
        entity="patient",
        entity_id=str(appt.patient_id),
        detail=f"nurse_id={body.nurse_id},appointment={appointment_id}",
        request=request,
    )
    return {"status": "assigned", "patient_id": appt.patient_id, "nurse_id": body.nurse_id, "assignment_id": row.id}


@router.post("/patients/{patient_id}/care-instructions")
def add_care_instruction(
    patient_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    assert_can_access_patient(db, user, patient_id)
    instruction = str(body.get("instruction", "")).strip()
    if not instruction:
        raise HTTPException(status_code=422, detail={"code": "EMPTY", "message": "Instruction required."})
    row = CareInstruction(patient_id=patient_id, doctor_id=_doctor_id(user), instruction=instruction)
    db.add(row)
    db.commit()
    return {"id": row.id, "status": "ok"}


@router.get("/appointments/{appointment_id}")
def get_appointment_consultations(
    appointment_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.ADMIN)),
):
    """Consultation list for an appointment (treat admin as an authorised viewer)."""
    appt = db.execute(
        select(Appointment).where(Appointment.appointment_id == appointment_id)
    ).scalar_one_or_none()
    if appt is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    if user.role == Role.DOCTOR and appt.doctor_id != _doctor_id(user):
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Not allowed."})
    consultations = db.execute(
        select(Consultation)
        .where(Consultation.appointment_id == appointment_id)
        .order_by(Consultation.created_at.desc())
    ).scalars().all()
    return [_consultation_payload(c) for c in consultations]


def _consultation_payload(consultation: Consultation) -> dict:
    return {
        "consultation_id": consultation.id,
        "status": consultation.status,
        "chief_complaint": consultation.chief_complaint,
        "symptoms": consultation.symptoms,
        "symptom_duration": consultation.symptom_duration,
        "observations": consultation.observations,
        "diagnosis": consultation.diagnosis,
        "advice": consultation.advice or consultation.treatment_plan,
        "doctor_notes": consultation.doctor_notes,
        "follow_up_date": consultation.follow_up_date.isoformat() if consultation.follow_up_date else None,
        "prescription_id": consultation.prescription_id,
        "amended_at": consultation.amended_at.isoformat() if consultation.amended_at else None,
        "amendment_reason": consultation.amendment_reason,
        "created_at": consultation.created_at.isoformat(),
        "updated_at": consultation.updated_at.isoformat(),
    }


@router.post("/appointments/{appointment_id}", status_code=201)
def create_consultation(
    appointment_id: str,
    body: ConsultationRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Create or update a consultation; writes the same data as the notes flow."""
    appt = _owned_appointment(db, appointment_id, user)
    return _save_consultation(db, appt, user, body, request)


@router.get("/prescriptions")
def list_prescriptions(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.PHARMACIST, Role.ADMIN)),
    status: str | None = None,
):
    """Doctors see their own prescriptions; pharmacists/admins see the queue."""
    query = select(Prescription)
    if user.role == Role.DOCTOR:
        query = query.where(Prescription.doctor_id == _doctor_id(user))
    if status:
        try:
            enum_status = PrescriptionStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail={"code": "INVALID_STATUS", "message": "Invalid status."})
        query = query.where(Prescription.status == enum_status)
    rows = db.execute(query.order_by(Prescription.created_at.desc())).scalars().all()
    return [
        {
            "prescription_id": r.prescription_id,
            "patient_id": r.patient_id,
            "doctor_id": r.doctor_id,
            "patient_name": r.patient.user.full_name if r.patient and r.patient.user else None,
            "status": r.status.value,
            "created_at": r.created_at.isoformat(),
            "items": [
                {
                    "medicine_id": i.medicine_id,
                    "medicine": i.medicine.name,
                    "medicine_name": i.medicine.name,
                    "dosage": i.dosage,
                    "frequency": i.frequency,
                    "duration_days": i.duration_days,
                    "quantity": i.quantity,
                    "quantity_dispensed": i.quantity_dispensed,
                    "instructions": i.instructions,
                }
                for i in r.items
            ],
        }
        for r in rows
    ]


@router.post("/prescriptions", status_code=201)
def create_prescription(
    body: PrescriptionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Create a standalone prescription for an authorized patient."""
    patient = db.get(PatientProfile, body.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})
    assert_can_access_patient(db, user, body.patient_id)
    if not body.items:
        raise HTTPException(status_code=422, detail={"code": "EMPTY", "message": "At least one medicine is required."})

    prescription_id = new_id(db, "prescription")
    prescription = Prescription(
        prescription_id=prescription_id,
        patient_id=body.patient_id,
        doctor_id=_doctor_id(user),
        status=PrescriptionStatus.ISSUED,
        notes=body.notes,
    )
    db.add(prescription)
    db.flush()
    for item in body.items:
        db.add(
            PrescriptionItem(
                prescription_id=prescription.id,
                medicine_id=item.medicine_id,
                dosage=item.dosage,
                frequency=item.frequency,
                duration_days=item.duration_days,
                quantity=item.quantity,
                instructions=item.instructions,
            )
        )
    pharmacy_service.ensure_queue_entry(db, prescription)
    db.commit()
    patient = db.get(PatientProfile, body.patient_id)
    if patient is not None:
        notification_service.notify(
            db,
            patient.user_id,
            "Prescription ready",
            f"Your prescription {prescription_id} is ready for pickup.",
            category="pharmacy",
        )
    log_audit(
        db,
        action="PRESCRIPTION_CREATED",
        user_id=user.id,
        user_role=user.role.value,
        entity="prescription",
        entity_id=prescription_id,
        detail="created",
        request=request,
    )
    return {"prescription_id": prescription_id, "status": PrescriptionStatus.ISSUED.value}


@router.post("/prescriptions/{prescription_id}/issue", status_code=200)
def issue_prescription(
    prescription_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Re-issue a draft prescription and refresh its pharmacy queue row."""
    prescription = db.execute(
        select(Prescription).where(Prescription.prescription_id == prescription_id)
    ).scalar_one_or_none()
    if prescription is None or prescription.doctor_id != _doctor_id(user):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Prescription not found."})
    if prescription.status == PrescriptionStatus.ISSUED:
        raise HTTPException(
            status_code=409,
            detail={"code": "ALREADY_ISSUED", "message": "This prescription is already issued."},
        )
    prescription.status = PrescriptionStatus.ISSUED
    pharmacy_service.ensure_queue_entry(db, prescription)
    pharmacy_service.sync_queue_status(db, prescription)
    db.commit()
    log_audit(
        db,
        action="PRESCRIPTION_ISSUED",
        user_id=user.id,
        user_role=user.role.value,
        entity="prescription",
        entity_id=prescription_id,
        detail="issued",
        request=request,
    )
    return {"prescription_id": prescription_id, "status": PrescriptionStatus.ISSUED.value}


@router.put("/nurse-assignments/{assignment_id}")
def doctor_update_assignment(
    assignment_id: int,
    body: NurseAssignmentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Doctor updates an assignment they created."""
    from app.routers.admin import _assignment_out_dict
    from app.services import nurse_service

    row = nurse_service.update_assignment(db, assignment_id, body, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_UPDATE",
        user_id=user.id,
        user_role=user.role.value,
        entity="patient_assignment",
        entity_id=str(row.id),
        detail="updated",
        request=request,
    )
    return _assignment_out_dict(db, row)


@router.delete("/nurse-assignments/{assignment_id}", status_code=204)
def doctor_cancel_assignment(
    assignment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    from app.services import nurse_service

    nurse_service.cancel_assignment(db, assignment_id, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_CANCEL",
        user_id=user.id,
        user_role=user.role.value,
        entity="patient_assignment",
        entity_id=str(assignment_id),
        detail="cancelled",
        request=request,
    )
    return None


@router.post("/patients/{patient_id}/assign-nurse", status_code=201)
def doctor_assign_nurse(
    patient_id: int,
    body: AssignNurseRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Doctor assigns a nurse to a patient they are authorized to manage."""
    from app.routers.admin import _assignment_out_dict
    from app.services import nurse_service

    assert_can_access_patient(db, user, patient_id)
    data = NurseAssignmentCreate(
        patient_id=patient_id,
        **body.model_dump(exclude={"patient_id"}, exclude_unset=True),
    )
    row = nurse_service.create_assignment(db, data, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_CREATE",
        user_id=user.id,
        user_role=user.role.value,
        entity="patient_assignment",
        entity_id=str(row.id),
        detail=f"patient {patient_id} -> nurse {body.nurse_id}",
        request=request,
    )
    return _assignment_out_dict(db, row)
