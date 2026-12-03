"""Doctor directory for booking: active doctors with a valid schedule on a date.

Also hosts the treating doctor's own patient list and vital monitoring views.
"""
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core.rbac import assert_can_access_patient, can_access_patient
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Consultation,
    Department,
    Diagnosis,
    DoctorSchedule,
    MedicalRecord,
    MedicalReport,
    NursingCareRecord,
    NursingNote,
    PatientAssignment,
    Prescription,
    Vitals,
)
from app.db.models.users import DoctorProfile, NurseProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.services import scheduling_service

router = APIRouter(prefix="/doctors", tags=["doctors"])


def _serialize_doctor(
    db: Session, doctor: DoctorProfile, account: User, department: Department | None
) -> dict:
    schedules = db.execute(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor.id, DoctorSchedule.is_active.is_(True)
        )
    ).scalars().all()
    return {
        "id": doctor.id,
        "doctor_id": doctor.doctor_id,
        "name": account.full_name,
        "specialization": doctor.specialization,
        "experience_years": doctor.experience_years,
        "department": department.name if department else None,
        "department_id": doctor.department_id,
        "is_available": doctor.is_available,
        "photo_url": doctor.photo_url,
        "schedules": [
            {
                "weekday": s.weekday,
                "shift": s.shift,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "slot_minutes": s.slot_minutes,
                "max_per_slot": s.max_per_slot,
                "valid_from": s.valid_from.isoformat() if s.valid_from else None,
                "valid_until": s.valid_until.isoformat() if s.valid_until else None,
            }
            for s in schedules
        ],
    }


@router.get("/departments")
def active_departments(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    """Active departments for booking dropdowns, with active doctor counts."""
    rows = db.execute(
        select(Department, func.count(DoctorProfile.id))
        .outerjoin(
            DoctorProfile,
            (DoctorProfile.department_id == Department.id)
            & (DoctorProfile.is_available.is_(True)),
        )
        .where(Department.is_active.is_(True))
        .group_by(Department.id)
        .order_by(Department.name)
    ).all()
    return [
        {"id": dept.id, "name": dept.name, "doctor_count": count}
        for dept, count in rows
    ]


@router.get("")
def list_doctors(
    day: date | None = Query(None, description="Only doctors with an active schedule on this date"),
    department_id: int | None = Query(None, description="Only doctors in this active department"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if department_id is not None:
        dept = db.get(Department, department_id)
        if dept is None or not dept.is_active:
            raise HTTPException(status_code=422, detail={"code": "INVALID_DEPARTMENT", "message": "Department not found."})
    query = (
        select(DoctorProfile, User, Department)
        .join(User, DoctorProfile.user_id == User.id)
        .outerjoin(Department, DoctorProfile.department_id == Department.id)
        .where(DoctorProfile.is_available.is_(True), User.is_active.is_(True))
        .order_by(User.full_name)
    )
    if department_id is not None:
        query = query.where(DoctorProfile.department_id == department_id, Department.is_active.is_(True))
    result = []
    for doc, account, dept in db.execute(query).all():
        if day is not None and not scheduling_service.doctor_has_schedule_on(db, doc.id, day):
            continue
        result.append(_serialize_doctor(db, doc, account, dept))
    return result


def _require_doctor(user: User) -> DoctorProfile:
    if user.role != Role.DOCTOR or user.doctor is None:
        raise HTTPException(
            status_code=403, detail={"code": "FORBIDDEN", "message": "Doctor profile required."}
        )
    return user.doctor


def _vital_payload(db: Session, row: Vitals) -> dict:
    nurse = None
    if row.recorded_by:
        nurse = db.execute(
            select(NurseProfile).where(NurseProfile.user_id == row.recorded_by)
        ).scalar_one_or_none()
    return {
        "id": row.id,
        "patient_id": row.patient_id,
        "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
        "temperature_c": row.temperature_c,
        "bp_systolic": row.bp_systolic,
        "bp_diastolic": row.bp_diastolic,
        "heart_rate": row.heart_rate,
        "spo2": row.spo2,
        "respiratory_rate": row.respiratory_rate,
        "weight_kg": row.weight_kg,
        "height_cm": row.height_cm,
        "bmi": row.bmi,
        "blood_sugar": row.blood_sugar,
        "pain_level": row.pain_level,
        "observations": row.observations,
        "care_notes": row.care_notes,
        "is_abnormal": row.is_abnormal,
        "abnormal_reasons": row.abnormal_reasons,
        "recorded_by": row.recorded_by,
        "nurse_id": nurse.id if nurse else None,
        "nurse_ref": nurse.nurse_id if nurse else None,
        "nurse_name": nurse.user.full_name if nurse and nurse.user else None,
        "assignment_id": row.assignment_id,
        "encounter_id": row.encounter_id,
        "doctor_id": row.doctor_id,
        "edited_at": row.edited_at.isoformat() if row.edited_at else None,
    }


def _care_payload(row: NursingCareRecord) -> dict:
    return {
        "id": row.id,
        "patient_id": row.patient_id,
        "nurse_id": row.nurse_id,
        "nurse_name": row.nurse.user.full_name if row.nurse and row.nurse.user else None,
        "care_details": row.care_details,
        "notes": row.notes,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
    }


def _doctor_patient_ids(db: Session, doctor: DoctorProfile) -> set[int]:
    """Every patient the doctor has actually treated or been assigned."""
    ids: set[int] = set()
    ids.update(
        db.execute(
            select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id)
        ).scalars().all()
    )
    ids.update(
        db.execute(
            select(Consultation.patient_id).where(Consultation.doctor_id == doctor.id)
        ).scalars().all()
    )
    ids.update(
        db.execute(
            select(PatientAssignment.patient_id).where(
                PatientAssignment.doctor_id == doctor.id,
                PatientAssignment.role == "DOCTOR",
                PatientAssignment.status != "Cancelled",
            )
        ).scalars().all()
    )
    ids.update(
        db.execute(
            select(Prescription.patient_id).where(Prescription.doctor_id == doctor.id)
        ).scalars().all()
    )
    return {pid for pid in ids if pid is not None}


@router.get("/me/patients")
def my_patients(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """The treating doctor's real patient list, never empty when patients exist."""
    doctor = _require_doctor(user)
    patient_ids = _doctor_patient_ids(db, doctor)
    now = scheduling_service.local_now()
    result = []
    for patient_id in patient_ids:
        profile = db.get(PatientProfile, patient_id)
        if profile is None or profile.user is None:
            continue
        appointments = db.execute(
            select(Appointment)
            .where(Appointment.patient_id == patient_id, Appointment.doctor_id == doctor.id)
            .order_by(Appointment.slot_start.desc())
        ).scalars().all()
        consultations = db.execute(
            select(Consultation)
            .where(Consultation.patient_id == patient_id, Consultation.doctor_id == doctor.id)
            .order_by(Consultation.created_at.desc())
        ).scalars().all()
        last_visit = None
        if consultations:
            last_visit = consultations[0].created_at.isoformat()
        elif appointments:
            last_visit = appointments[0].slot_start.isoformat()
        next_appointment = next(
            (
                a
                for a in reversed(appointments)
                if a.slot_start >= now
                and a.status in (AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED, AppointmentStatus.CHECKED_IN)
            ),
            None,
        )
        latest_vitals = db.execute(
            select(Vitals)
            .where(Vitals.patient_id == patient_id)
            .order_by(Vitals.recorded_at.desc(), Vitals.id.desc())
            .limit(1)
        ).scalars().first()
        abnormal_count = db.execute(
            select(func.count(Vitals.id)).where(
                Vitals.patient_id == patient_id, Vitals.is_abnormal.is_(True)
            )
        ).scalar_one()
        nurse_rows = db.execute(
            select(NurseProfile)
            .join(PatientAssignment, PatientAssignment.nurse_id == NurseProfile.id)
            .where(
                PatientAssignment.patient_id == patient_id,
                PatientAssignment.status != "Cancelled",
            )
        ).scalars().all()
        seen_nurses: set[int] = set()
        nurses = []
        for n in nurse_rows:
            if n.id in seen_nurses:
                continue
            seen_nurses.add(n.id)
            nurses.append(n)
        pending_care = db.execute(
            select(func.count(NursingCareRecord.id)).where(
                NursingCareRecord.patient_id == patient_id,
                NursingCareRecord.status == "PENDING",
            )
        ).scalar_one()
        latest_consultation = consultations[0] if consultations else None
        result.append(
            {
                "patient_id": patient_id,
                "patient_ref": profile.patient_id,
                "name": profile.user.full_name,
                "gender": profile.gender,
                "blood_group": profile.blood_group,
                "allergies": profile.allergies,
                "chronic_conditions": profile.chronic_conditions,
                "last_visit": last_visit,
                "last_appointment_date": appointments[0].slot_start.isoformat() if appointments else None,
                "consultation_date": latest_consultation.created_at.isoformat() if latest_consultation else None,
                "consultation_status": latest_consultation.status if latest_consultation else None,
                "latest_diagnosis": latest_consultation.diagnosis if latest_consultation else None,
                "latest_observations": latest_consultation.observations if latest_consultation else None,
                "follow_up_date": latest_consultation.follow_up_date.isoformat() if latest_consultation and latest_consultation.follow_up_date else None,
                "next_appointment": next_appointment.slot_start.isoformat() if next_appointment else None,
                "appointment_count": len(appointments),
                "consultation_count": len(consultations),
                "latest_vitals_at": latest_vitals.recorded_at.isoformat() if latest_vitals else None,
                "latest_vitals_abnormal": bool(latest_vitals and latest_vitals.is_abnormal),
                "abnormal_vitals_count": int(abnormal_count or 0),
                "nurses": [
                    {"id": n.id, "nurse_id": n.nurse_id, "name": n.user.full_name if n.user else None}
                    for n in nurses
                    if n.user
                ],
                "pending_care_records": int(pending_care or 0),
            }
        )
    result.sort(key=lambda r: (r["last_visit"] or "", r["name"]), reverse=True)
    return result


@router.get("/patients/{patient_id}/vitals")
def doctor_patient_vitals(
    patient_id: int,
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    abnormal_only: bool = Query(False),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Vitals history with date range, abnormal filter and per-nurse attribution."""
    _require_doctor(user)
    assert_can_access_patient(db, user, patient_id)
    query = select(Vitals).where(Vitals.patient_id == patient_id)
    if from_date is not None:
        query = query.where(Vitals.recorded_at >= datetime.combine(from_date, time.min))
    if to_date is not None:
        query = query.where(Vitals.recorded_at <= datetime.combine(to_date, time.max))
    if abnormal_only:
        query = query.where(Vitals.is_abnormal.is_(True))
    rows = db.execute(
        query.order_by(Vitals.recorded_at.desc(), Vitals.id.desc())
    ).scalars().all()
    return {
        "patient_id": patient_id,
        "from_date": from_date.isoformat() if from_date else None,
        "to_date": to_date.isoformat() if to_date else None,
        "count": len(rows),
        "abnormal_count": sum(1 for r in rows if r.is_abnormal),
        "readings": [_vital_payload(db, row) for row in rows],
    }


@router.get("/patients/{patient_id}/care-records")
def doctor_patient_care_records(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Read-only nursing care records for a treated patient."""
    _require_doctor(user)
    assert_can_access_patient(db, user, patient_id)
    rows = db.execute(
        select(NursingCareRecord)
        .where(NursingCareRecord.patient_id == patient_id)
        .order_by(NursingCareRecord.created_at.desc(), NursingCareRecord.id.desc())
    ).scalars().all()
    return [_care_payload(row) for row in rows]


@router.get("/patients/{patient_id}/vitals/pdf")
def doctor_patient_vitals_pdf(
    patient_id: int,
    request: Request,
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.ADMIN)),
):
    _require_doctor(user) if user.role == Role.DOCTOR else None
    assert_can_access_patient(db, user, patient_id)
    from app.pdf.generator import build_vitals_pdf

    content = build_vitals_pdf(db, patient_id, from_date=from_date, to_date=to_date)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="vitals-{patient_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/patients/{patient_id}/history")
def doctor_patient_history(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR)),
):
    """Full role-appropriate history: consultations, vitals, prescriptions, reports, nursing."""
    _require_doctor(user)
    assert_can_access_patient(db, user, patient_id)
    from app.routers.consultation import _summary_payload

    return _summary_payload(db, patient_id)


@router.get("/patients/{patient_id}/history/pdf")
def doctor_patient_history_pdf(
    patient_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.ADMIN)),
):
    if user.role == Role.DOCTOR:
        _require_doctor(user)
    assert_can_access_patient(db, user, patient_id)
    from app.pdf.generator import build_medical_history_pdf

    content = build_medical_history_pdf(db, patient_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="medical-history-{patient_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.get("/{doctor_id}")
def doctor_detail(
    doctor_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = db.execute(
        select(DoctorProfile, User, Department)
        .join(User, DoctorProfile.user_id == User.id)
        .outerjoin(Department, DoctorProfile.department_id == Department.id)
        .where(
            DoctorProfile.id == doctor_id,
            DoctorProfile.is_available.is_(True),
            User.is_active.is_(True),
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Doctor not found."},
        )
    doc, account, dept = row
    return _serialize_doctor(db, doc, account, dept)
