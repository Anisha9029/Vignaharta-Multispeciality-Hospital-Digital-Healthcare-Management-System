"""Nurse scheduling and vitals service layer.

Keeps routers thin: overlap validation, assignment CRUD and vitals access live here.
"""
from datetime import date, datetime, time
from typing import Sequence

from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.domain import VitalsIn

def evaluate_abnormal(v: VitalsIn, db: Session | None = None) -> list[str]:
    """Return descriptive flags for out-of-range readings using configurable ranges."""
    from app.core.vital_thresholds import evaluate_values, load_thresholds

    values = {
        "temperature_c": v.temperature_c,
        "bp_systolic": v.bp_systolic,
        "bp_diastolic": v.bp_diastolic,
        "heart_rate": v.heart_rate,
        "spo2": v.spo2,
        "respiratory_rate": v.respiratory_rate,
        "blood_sugar": v.blood_sugar,
        "pain_level": v.pain_level,
    }
    thresholds = load_thresholds(db) if db is not None else None
    return evaluate_values(values, thresholds)


from fastapi import HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.rbac import can_access_patient
from app.db.models.clinical import Appointment, CareInstruction, NursingNote, PatientAssignment, Prescription, Vitals
from app.db.models.users import NurseProfile, PatientProfile, Role, User
from app.schemas.domain import NurseAssignmentCreate, NurseAssignmentUpdate

VALID_SHIFTS = {"Morning", "Afternoon", "Evening", "Night"}
VALID_STATUSES = {"Active", "Cancelled", "Completed"}

def _time_value(value: str | None) -> str | None:
    if value is None:
        return None
    parts = str(value).split(":")
    return f"{int(parts[0]):02d}:{int(parts[1]):02d}" if len(parts) >= 2 else str(value)

def _overlaps(a_start: str | None, a_end: str | None, b_start: str | None, b_end: str | None) -> bool:
    if not (a_start and a_end and b_start and b_end):
        return False
    return a_start < b_end and b_start < a_end

def list_assignments(
    db: Session,
    *,
    nurse_id: int | None = None,
    patient_id: int | None = None,
    assignment_date: date | None = None,
    status: str | None = None,
    actor: User | None = None,
    admin: bool = False,
) -> Sequence[PatientAssignment]:
    q = select(PatientAssignment)
    if nurse_id is not None:
        q = q.where(PatientAssignment.nurse_id == nurse_id)
    if patient_id is not None:
        q = q.where(PatientAssignment.patient_id == patient_id)
    if assignment_date is not None:
        q = q.where(PatientAssignment.assignment_date == assignment_date)
    if status is not None:
        q = q.where(PatientAssignment.status == status)

    if not admin and actor is not None and actor.role == Role.NURSE:
        if actor.nurse is None:
            return []
        q = q.where(PatientAssignment.nurse_id == actor.nurse.id)
    # Cancelled assignments are removed from active rosters; the admin endpoint
    # passes admin=True and therefore still sees them.
    if not admin:
        q = q.where(PatientAssignment.status != "Cancelled")

    return db.execute(q.order_by(PatientAssignment.assigned_at.desc())).scalars().all()

def create_assignment(db: Session, data: NurseAssignmentCreate, actor: User) -> PatientAssignment:
    if actor.role not in (Role.ADMIN, Role.DOCTOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only administrators or doctors can create nurse assignments."},
        )

    patient = db.execute(select(PatientProfile).where(PatientProfile.id == data.patient_id)).scalar_one_or_none()
    if patient is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})
    nurse = db.execute(select(NurseProfile).where(NurseProfile.id == data.nurse_id)).scalar_one_or_none()
    if nurse is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Nurse not found."})

    # Nurse must be active
    if not nurse.user.is_active:
        raise HTTPException(
            status_code=422,
            detail={"code": "NURSE_INACTIVE", "message": "This nurse is not active and cannot be assigned."},
        )

    # Doctor authorization: only patients they are authorized to manage
    if actor.role == Role.DOCTOR:
        if actor.doctor is None:
            raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Doctor profile not found."})
        if not can_access_patient(db, actor, data.patient_id):
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})

    if data.shift and data.shift not in VALID_SHIFTS:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_SHIFT", "message": "Shift must be Morning, Afternoon, Evening or Night."},
        )

    start = _time_value(data.start_time)
    end = _time_value(data.end_time)

    if data.assignment_date and (start or end):
        existing = db.execute(
            select(PatientAssignment).where(
                PatientAssignment.nurse_id == data.nurse_id,
                PatientAssignment.status == "Active",
                PatientAssignment.assignment_date == data.assignment_date,
            )
        ).scalars().all()
        for other in existing:
            o_start = _time_value(other.start_time)
            o_end = _time_value(other.end_time)
            if _overlaps(start, end, o_start, o_end):
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "SCHEDULE_CONFLICT",
                        "message": (
                            f"Nurse {nurse.nurse_id} already has an active assignment on "
                            f"{data.assignment_date.isoformat()} "
                            f"{o_start or ''}-{o_end or ''} that overlaps this slot."
                        ),
                    },
                )

    doctor_id = actor.doctor.id if actor.role == Role.DOCTOR else data.doctor_id if hasattr(data, 'doctor_id') else None

    row = PatientAssignment(
        patient_id=data.patient_id,
        nurse_id=data.nurse_id,
        doctor_id=doctor_id,
        role="NURSE",
        condition_status="Stable",
        assignment_date=data.assignment_date,
        start_time=start,
        end_time=end,
        shift=data.shift,
        status="Active",
        notes=data.notes,
        appointment_id=data.appointment_id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

def get_assignment(db: Session, assignment_id: int) -> PatientAssignment | None:
    return db.get(PatientAssignment, assignment_id)

def update_assignment(db: Session, assignment_id: int, data: NurseAssignmentUpdate, actor: User) -> PatientAssignment:
    row = get_assignment(db, assignment_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Assignment not found."})
    if actor.role != Role.ADMIN:
        # Doctor can update assignments they created
        if actor.role == Role.DOCTOR and actor.doctor is not None and row.doctor_id == actor.doctor.id:
            pass
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Only an administrator or the assigning doctor can edit assignments."},
            )

    if data.nurse_id is not None:
        nurse = db.get(NurseProfile, data.nurse_id)
        if nurse is None:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Nurse not found."})
        row.nurse_id = data.nurse_id
    if data.appointment_id is not None:
        row.appointment_id = data.appointment_id
    if data.assignment_date is not None:
        row.assignment_date = data.assignment_date
    if data.start_time is not None:
        row.start_time = _time_value(data.start_time)
    if data.end_time is not None:
        row.end_time = _time_value(data.end_time)
    if data.shift is not None:
        if data.shift not in VALID_SHIFTS:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_SHIFT", "message": "Shift must be Morning, Afternoon, Evening or Night."},
            )
        row.shift = data.shift
    if data.status is not None:
        if data.status not in VALID_STATUSES:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_STATUS", "message": "Status must be Active, Cancelled or Completed."},
            )
        row.status = data.status
    if data.notes is not None:
        row.notes = data.notes
    if data.condition_status is not None:
        row.condition_status = data.condition_status

    if row.status == "Active" and row.assignment_date and (row.start_time or row.end_time):
        existing = db.execute(
            select(PatientAssignment).where(
                PatientAssignment.id != row.id,
                PatientAssignment.nurse_id == row.nurse_id,
                PatientAssignment.status == "Active",
                PatientAssignment.assignment_date == row.assignment_date,
            )
        ).scalars().all()
        for other in existing:
            if _overlaps(row.start_time, row.end_time, _time_value(other.start_time), _time_value(other.end_time)):
                raise HTTPException(
                    status_code=409,
                    detail={"code": "SCHEDULE_CONFLICT", "message": "Updated slot overlaps an existing active assignment."},
                )

    db.commit()
    db.refresh(row)
    return row

def cancel_assignment(db: Session, assignment_id: int, actor: User) -> PatientAssignment:
    row = get_assignment(db, assignment_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Assignment not found."})
    if actor.role != Role.ADMIN:
        # Doctor can cancel assignments they created
        if actor.role == Role.DOCTOR and actor.doctor is not None and row.doctor_id == actor.doctor.id:
            pass
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Only an administrator or the assigning doctor can cancel assignments."},
            )
    row.status = "Cancelled"
    db.commit()
    db.refresh(row)
    return row

def create_nursing_note(
    db: Session,
    patient_id: int,
    nurse_id: int | None,
    note: str,
    actor: User | None = None,
) -> NursingNote:
    """Persist a nursing note only for an active nurse-patient assignment."""
    text = (note or "").strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY", "message": "Note required."},
        )
    if actor is not None and not can_access_patient(db, actor, patient_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Record not found."},
        )
    if db.get(PatientProfile, patient_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Patient not found."},
        )
    if nurse_id is None or db.get(NurseProfile, nurse_id) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Nurse profile required."},
        )
    active = db.execute(
        select(PatientAssignment.id).where(
            PatientAssignment.patient_id == patient_id,
            PatientAssignment.nurse_id == nurse_id,
            PatientAssignment.status != "Cancelled",
        )
    ).first()
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "NOT_ASSIGNED", "message": "Not assigned to this patient."},
        )
    row = NursingNote(patient_id=patient_id, nurse_id=nurse_id, note=text)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_vitals_for_patient(db: Session, patient_id: int, actor: User) -> Sequence[Vitals]:
    if not can_access_patient(db, actor, patient_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Record not found."},
        )
    rows = (
        db.execute(
            select(Vitals)
            .where(Vitals.patient_id == patient_id)
            .order_by(Vitals.recorded_at.desc())
            .limit(50)
        )
        .scalars()
        .all()
    )
    return rows


def record_vitals(
    patient_id: int,
    body: VitalsIn,
    db: Session,
    user: User,
):
    """Persist a vitals report linked to patient, nurse, assignment and doctor.

    Notification failures are logged but never roll back the saved readings.
    """
    from app.core.rbac import assert_can_access_patient
    from app.db.models.clinical import Appointment, Vitals
    from app.db.models.users import DoctorProfile
    from app.services import notification_service
    from app.services.scheduling_service import local_now

    assert_can_access_patient(db, user, patient_id)
    if user.nurse is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Nurse profile required."},
        )
    assignment = db.execute(
        select(PatientAssignment)
        .where(
            PatientAssignment.patient_id == patient_id,
            PatientAssignment.nurse_id == user.nurse.id,
            PatientAssignment.status != "Cancelled",
        )
        .order_by(PatientAssignment.assigned_at.desc())
    ).scalars().first()
    if assignment is None:
        raise HTTPException(
            status_code=403,
            detail={"code": "NOT_ASSIGNED", "message": "Not assigned to this patient."},
        )

    reasons = evaluate_abnormal(body, db)
    doctor_profile_id = assignment.doctor_id
    if not doctor_profile_id:
        doctor_profile_id = db.execute(
            select(PatientAssignment.doctor_id).where(
                PatientAssignment.patient_id == patient_id,
                PatientAssignment.role == "DOCTOR",
                PatientAssignment.doctor_id.is_not(None),
            )
        ).scalars().first()
    if not doctor_profile_id:
        doctor_profile_id = db.execute(
            select(Appointment.doctor_id)
            .where(Appointment.patient_id == patient_id)
            .order_by(Appointment.slot_start.desc())
        ).scalars().first()

    # Link the reading to the patient's current encounter when one is open.
    from app.db.models.clinical import Consultation

    encounter_id = body.encounter_id if getattr(body, "encounter_id", None) else assignment.appointment_id
    consultation_id = db.execute(
        select(Consultation.id)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.id.desc())
    ).scalars().first()

    doctor = db.get(DoctorProfile, doctor_profile_id) if doctor_profile_id else None
    recorded_at = body.recorded_at or local_now()
    vitals = Vitals(
        patient_id=patient_id,
        recorded_by=user.id,
        assignment_id=assignment.id,
        doctor_id=doctor_profile_id,
        encounter_id=consultation_id,
        temperature_c=body.temperature_c,
        bp_systolic=body.bp_systolic,
        bp_diastolic=body.bp_diastolic,
        heart_rate=body.heart_rate,
        respiratory_rate=body.respiratory_rate,
        spo2=body.spo2,
        weight_kg=body.weight_kg,
        height_cm=body.height_cm,
        bmi=round(body.weight_kg / ((body.height_cm or 0) / 100) ** 2, 2)
        if body.height_cm and body.height_cm > 0
        else None,
        blood_sugar=body.blood_sugar,
        pain_level=body.pain_level,
        observations=body.observations,
        care_notes=body.care_notes,
        is_abnormal=bool(reasons),
        abnormal_reasons=", ".join(reasons) if reasons else None,
        recorded_at=recorded_at,
    )
    db.add(vitals)
    db.commit()
    db.refresh(vitals)

    if doctor and doctor.user_id:
        try:
            patient_name = vitals.patient.user.full_name if vitals.patient and vitals.patient.user else str(patient_id)
            nurse_name = user.nurse.full_name if user.nurse else user.full_name
            notification_service.notify(
                db,
                doctor.user_id,
                "New Vitals Report",
                f"{nurse_name} recorded vitals for {patient_name} (report #{vitals.id}).",
                category="vitals",
                link=f"/doctor/patients/{patient_id}",
                dedupe_key=f"vitals:{vitals.id}:recorded",
            )
            if reasons:
                notification_service.notify(
                    db,
                    doctor.user_id,
                    "Abnormal Vitals Alert",
                    f"{patient_name}: {', '.join(reasons)}",
                    category="critical_alert",
                    link=f"/doctor/patients/{patient_id}",
                    dedupe_key=f"vitals:{vitals.id}:abnormal",
                )
            vitals.notified_at = local_now()
            db.commit()
        except Exception:  # noqa: BLE001 - saved vitals must survive notification failure
            import logging

            db.rollback()
            logging.getLogger("app").exception("vitals notification failed for report %s", vitals.id)
    return vitals


def update_vitals(db: Session, vitals_id: int, body: VitalsIn, actor: User):
    """Correct a vitals reading while preserving the original values + audit.

    Nothing is overwritten silently: the previous readings are snapshotted as
    JSON in ``original_values`` and the editor and time are recorded.
    """
    import json

    from app.services.scheduling_service import local_now

    if actor.nurse is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Nurse profile required."},
        )
    row = db.get(Vitals, vitals_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Vitals not found."})
    if not can_access_patient(db, actor, row.patient_id):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Vitals not found."})

    snapshot = {
        "temperature_c": row.temperature_c,
        "bp_systolic": row.bp_systolic,
        "bp_diastolic": row.bp_diastolic,
        "heart_rate": row.heart_rate,
        "spo2": row.spo2,
        "respiratory_rate": row.respiratory_rate,
        "weight_kg": row.weight_kg,
        "height_cm": row.height_cm,
        "blood_sugar": row.blood_sugar,
        "pain_level": row.pain_level,
        "observations": row.observations,
        "care_notes": row.care_notes,
        "is_abnormal": row.is_abnormal,
        "abnormal_reasons": row.abnormal_reasons,
        "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
    }
    row.original_values = json.dumps(snapshot)

    for field in (
        "temperature_c",
        "bp_systolic",
        "bp_diastolic",
        "heart_rate",
        "spo2",
        "respiratory_rate",
        "weight_kg",
        "height_cm",
        "blood_sugar",
        "pain_level",
        "observations",
        "care_notes",
    ):
        value = getattr(body, field)
        if value is not None:
            setattr(row, field, value)
    if body.weight_kg is not None and body.height_cm:
        row.bmi = round(body.weight_kg / ((body.height_cm or 0) / 100) ** 2, 2)

    reasons = evaluate_abnormal(
        VitalsIn(
            patient_id=row.patient_id,
            temperature_c=row.temperature_c,
            bp_systolic=row.bp_systolic,
            bp_diastolic=row.bp_diastolic,
            heart_rate=row.heart_rate,
            spo2=row.spo2,
            respiratory_rate=row.respiratory_rate,
            weight_kg=row.weight_kg,
            height_cm=row.height_cm,
            blood_sugar=row.blood_sugar,
            pain_level=row.pain_level,
        ),
        db,
    )
    row.is_abnormal = bool(reasons)
    row.abnormal_reasons = ", ".join(reasons) if reasons else None
    row.edited_at = local_now()
    row.edited_by = actor.id
    db.commit()
    db.refresh(row)
    return row


def create_care_record(
    db: Session,
    *,
    patient_id: int,
    nurse_id: int,
    care_details: str,
    notes: str | None,
    encounter_id: int | None,
    status_value: str,
    actor: User,
):
    from app.db.models.clinical import NursingCareRecord

    text = (care_details or "").strip()
    if not text:
        raise HTTPException(
            status_code=422, detail={"code": "EMPTY", "message": "Care details are required."}
        )
    if status_value not in {"PENDING", "COMPLETED"}:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_STATUS", "message": "Status must be PENDING or COMPLETED."},
        )
    if not can_access_patient(db, actor, patient_id):
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient not found."})
    assignment = db.execute(
        select(PatientAssignment)
        .where(
            PatientAssignment.patient_id == patient_id,
            PatientAssignment.nurse_id == nurse_id,
            PatientAssignment.status != "Cancelled",
        )
        .order_by(PatientAssignment.assigned_at.desc())
    ).scalars().first()
    if assignment is None:
        raise HTTPException(
            status_code=403,
            detail={"code": "NOT_ASSIGNED", "message": "Not assigned to this patient."},
        )
    row = NursingCareRecord(
        patient_id=patient_id,
        nurse_id=nurse_id,
        doctor_id=assignment.doctor_id,
        assignment_id=assignment.id,
        encounter_id=encounter_id,
        care_details=text,
        notes=notes,
        status=status_value,
        created_by=actor.id,
        completed_at=None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_care_records(db: Session, patient_id: int):
    from app.db.models.clinical import NursingCareRecord

    return (
        db.execute(
            select(NursingCareRecord)
            .where(NursingCareRecord.patient_id == patient_id)
            .order_by(NursingCareRecord.created_at.desc(), NursingCareRecord.id.desc())
        )
        .scalars()
        .all()
    )


def complete_care_record(
    db: Session, record_id: int, notes: str | None, actor: User
):
    from app.db.models.clinical import NursingCareRecord
    from app.services.scheduling_service import local_now

    row = db.get(NursingCareRecord, record_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Care record not found."})
    if actor.nurse is None or row.nurse_id != actor.nurse.id:
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "Only the authoring nurse can complete this record."},
        )
    if row.status == "COMPLETED":
        raise HTTPException(
            status_code=409,
            detail={"code": "ALREADY_COMPLETED", "message": "This care record is already completed."},
        )
    row.status = "COMPLETED"
    row.completed_at = local_now()
    row.completed_by = actor.id
    if notes is not None:
        row.notes = notes
    db.commit()
    db.refresh(row)
    return row
