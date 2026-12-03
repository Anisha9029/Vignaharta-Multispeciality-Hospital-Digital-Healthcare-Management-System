"""Appointments: slots, booking, listing by role, status transitions."""
from datetime import date as date_type
from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_current_user, require_roles
from app.core.rbac import assert_can_access_patient
from app.db.models.clinical import Appointment, AppointmentStatus, Department, MedicalRecord, PatientAssignment
from app.db.models.users import DoctorProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.schemas.domain import AppointmentBookRequest, AppointmentOut, NurseAssignmentCreate, SlotsResponse
from app.services import appointment_service, notification_service, nurse_service, scheduling_service

router = APIRouter(prefix="/appointments", tags=["appointments"])

ACTIVE = [
    AppointmentStatus.PENDING,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.CHECKED_IN,
    AppointmentStatus.IN_CONSULTATION,
]


@router.get("/doctors/{doctor_id}/slots", response_model=SlotsResponse)
def get_slots(
    doctor_id: int,
    day: date_type = Query(..., description="Requested date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return appointment_service.generate_slots(db, doctor_id, day)


@router.post("", status_code=201)
def book(
    body: AppointmentBookRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.PATIENT)),
):
    patient = db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user.id)
    ).scalar_one_or_none()
    if patient is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient profile missing."})
    appt = appointment_service.book_appointment(
        db,
        patient_id=patient.id,
        doctor_id=body.doctor_id,
        department_id=body.department_id,
        slot_start=body.slot_start,
        reason=body.reason,
        is_follow_up=body.is_follow_up,
        request=request,
    )
    return {"appointment_id": appt.appointment_id, "status": appt.status.value}


@router.get("/my")
def my_appointments(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role == Role.PATIENT:
        patient = db.execute(
            select(PatientProfile).where(PatientProfile.user_id == user.id)
        ).scalar_one()
        rows = db.execute(
            select(Appointment, DoctorProfile, Department)
            .join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id)
            .outerjoin(Department, Appointment.department_id == Department.id)
            .where(Appointment.patient_id == patient.id)
            .order_by(Appointment.slot_start.desc())
        ).all()
    elif user.role == Role.DOCTOR:
        rows = db.execute(
            select(Appointment, DoctorProfile, Department)
            .join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id)
            .outerjoin(Department, Appointment.department_id == Department.id)
            .where(Appointment.doctor_id == user.doctor.id)
            .order_by(Appointment.slot_start.desc())
        ).all()
    else:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Not allowed."})

    out = []
    for appt, doc, dept in rows:
        out.append(
            {
                "appointment_id": appt.appointment_id,
                "slot_start": appt.slot_start.isoformat(),
                "status": appt.status.value,
                "reason": appt.reason,
                "is_follow_up": appt.is_follow_up,
                "doctor_name": doc.user.full_name if doc.user else None,
                "doctor_id": doc.id,
                "doctor_photo_url": doc.photo_url,
                "doctor_specialization": doc.specialization,
                "department": dept.name if dept else None,
                "patient_name": appt.patient.user.full_name if appt.patient and appt.patient.user else None,
            }
        )
    return out


@router.get("/doctor/today")
def doctor_today(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.DOCTOR))):
    today = scheduling_service.local_today()
    tomorrow = today + timedelta(days=1)
    rows = db.execute(
        select(Appointment)
        .where(
            Appointment.doctor_id == user.doctor.id,
            Appointment.slot_start >= datetime.combine(today, time.min),
            Appointment.slot_start < datetime.combine(tomorrow, time.min),
            Appointment.status.notin_([AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW]),
        )
        .order_by(Appointment.slot_start)
    ).scalars().all()
    return [
        {
            "appointment_id": a.appointment_id,
            "patient_id": a.patient_id,
            "patient_name": a.patient.user.full_name if a.patient and a.patient.user else None,
            "slot_start": a.slot_start.isoformat(),
            "status": a.status.value,
            "reason": a.reason,
            "is_follow_up": a.is_follow_up,
        }
        for a in rows
    ]


def _get_appointment(db: Session, appointment_id: str) -> Appointment:
    appt = db.execute(
        select(Appointment).where(Appointment.appointment_id == appointment_id)
    ).scalar_one_or_none()
    if appt is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    return appt


TRANSITIONS: dict[AppointmentStatus, set[AppointmentStatus]] = {
    AppointmentStatus.PENDING: {AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED},
    AppointmentStatus.CONFIRMED: {AppointmentStatus.CHECKED_IN, AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW},
    AppointmentStatus.CHECKED_IN: {AppointmentStatus.IN_CONSULTATION, AppointmentStatus.NO_SHOW},
    AppointmentStatus.IN_CONSULTATION: {AppointmentStatus.COMPLETED},
}


def _assign_nurse_after_confirmation(
    db: Session, appt: Appointment, actor: User
) -> dict | None:
    """Create a real, schedule-eligible nurse assignment once a doctor confirms."""
    existing = db.execute(
        select(PatientAssignment).where(
            PatientAssignment.appointment_id == appt.id,
            PatientAssignment.status == "Active",
        )
    ).scalar_one_or_none()
    if existing is not None:
        return None

    schedules = scheduling_service.doctor_schedules_for_date(db, appt.doctor_id, appt.slot_start.date())
    duration = 30
    for schedule in schedules:
        window_start, window_end = scheduling_service.schedule_window_for_date(
            appt.slot_start.date(), schedule
        )
        if window_start <= appt.slot_start < window_end:
            duration = schedule.slot_minutes
            break
    end = appt.slot_start + timedelta(minutes=duration)
    eligible = scheduling_service.nurses_for_care_period(db, appt.slot_start, end)
    if not eligible:
        return None
    nurse = eligible[0]
    try:
        assignment = nurse_service.create_assignment(
            db,
            NurseAssignmentCreate(
                patient_id=appt.patient_id,
                nurse_id=nurse["id"],
                appointment_id=appt.id,
                assignment_date=appt.slot_start.date(),
                start_time=appt.slot_start.strftime("%H:%M"),
                end_time=end.strftime("%H:%M"),
                shift=str(nurse["shift"]).title(),
                notes="Assigned automatically after appointment confirmation.",
            ),
            actor,
        )
        assignment.doctor_id = appt.doctor_id
        db.commit()
    except HTTPException:
        return None
    patient = db.get(PatientProfile, appt.patient_id)
    if patient is not None:
        notification_service.notify(
            db,
            patient.user_id,
            "Nurse assigned",
            f"{nurse['full_name']} has been assigned to your confirmed appointment {appt.appointment_id}.",
            category="nursing",
            link="/patient/appointments",
        )
    log_audit(
        db,
        action="NURSE_ASSIGNED_AFTER_CONFIRMATION",
        user_id=actor.id,
        user_role=actor.role.value,
        entity="patient_assignment",
        entity_id=str(assignment.id),
        detail=f"appointment={appt.appointment_id}; nurse={nurse['nurse_id']}",
    )
    return {
        "assignment_id": assignment.id,
        "nurse_id": nurse["id"],
        "nurse_name": nurse["full_name"],
        "start_time": appt.slot_start.strftime("%H:%M"),
        "end_time": end.strftime("%H:%M"),
        "shift": str(nurse["shift"]).title(),
    }


@router.post("/{appointment_id}/status")
def update_status(
    appointment_id: str,
    status_body: dict,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    appt = _get_appointment(db, appointment_id)
    try:
        target = AppointmentStatus(status_body.get("status"))
    except ValueError:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STATUS", "message": "Unknown status."})

    # Patients may cancel their own booking; staff drive the clinical flow.
    if user.role == Role.PATIENT:
        patient = db.execute(
            select(PatientProfile).where(PatientProfile.user_id == user.id)
        ).scalar_one()
        if appt.patient_id != patient.id:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
        if target != AppointmentStatus.CANCELLED:
            raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "You can only cancel."})
    elif user.role == Role.DOCTOR:
        if user.doctor is None or appt.doctor_id != user.doctor.id:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    elif user.role == Role.NURSE:
        if target not in (AppointmentStatus.CHECKED_IN, AppointmentStatus.IN_CONSULTATION, AppointmentStatus.COMPLETED):
            raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Nurses can only record check-in and consultation progress."})
        # A nurse may only progress care for a patient actually assigned to them.
        assert_can_access_patient(db, user, appt.patient_id)
    elif user.role == Role.ADMIN:
        pass
    else:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Not allowed."})

    if target not in TRANSITIONS.get(appt.status, set()):
        raise HTTPException(
            status_code=409,
            detail={"code": "INVALID_TRANSITION", "message": f"Cannot move from {appt.status.value} to {target.value}."},
        )

    now = scheduling_service.local_now()
    appt.status = target
    if target == AppointmentStatus.CHECKED_IN:
        appt.checked_in_at = now
    elif target == AppointmentStatus.IN_CONSULTATION:
        appt.started_at = now
    elif target == AppointmentStatus.COMPLETED:
        appt.completed_at = now
    elif target == AppointmentStatus.CANCELLED:
        appt.cancelled_at = now
    db.commit()

    if target in (AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED):
        notification_service.notify_appointment_update(
            db,
            appt,
            f"Your appointment {appt.appointment_id} is now {target.value.replace('_', ' ').lower()}.",
        )
    log_audit(
        db,
        action="APPOINTMENT_STATUS",
        user_id=user.id,
        user_role=user.role.value,
        entity="appointment",
        entity_id=appt.appointment_id,
        detail=f"{target.value}",
        request=request,
    )
    assignment = None
    if target == AppointmentStatus.CONFIRMED and user.role in (Role.ADMIN, Role.DOCTOR):
        assignment = _assign_nurse_after_confirmation(db, appt, user)
    return {
        "appointment_id": appt.appointment_id,
        "status": appt.status.value,
        "nurse_assignment": assignment,
    }

