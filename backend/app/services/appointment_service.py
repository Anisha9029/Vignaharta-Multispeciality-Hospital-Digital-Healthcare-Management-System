"""Dynamic appointment slot generation and double-booking-safe booking.

Slots are derived from active doctor schedules (shift times, breaks, duration,
capacity and valid date ranges), never hardcoded. A row lock on the doctor is
held for the whole booking transaction so concurrent bookings cannot exceed
the configured capacity for a slot.
"""
from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.ids import new_id
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Department,
    DoctorLeave,
)
from app.db.models.users import DoctorProfile, Role, User
from app.services import scheduling_service as scheduling

ACTIVE_STATUSES = [
    AppointmentStatus.PENDING,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.CHECKED_IN,
    AppointmentStatus.IN_CONSULTATION,
    AppointmentStatus.COMPLETED,
]


def _doctor(db: Session, doctor_id: int, locked: bool = False) -> DoctorProfile | None:
    query = select(DoctorProfile).where(DoctorProfile.id == doctor_id)
    if locked:
        query = query.with_for_update()
    return db.execute(query).scalar_one_or_none()


def _is_on_leave(db: Session, doctor_id: int, day: date) -> bool:
    return db.execute(
        select(DoctorLeave.id).where(
            DoctorLeave.doctor_id == doctor_id,
            DoctorLeave.is_active.is_(True),
            DoctorLeave.start_date <= day,
            DoctorLeave.end_date >= day,
        )
    ).first() is not None


def generate_slots(db: Session, doctor_id: int, day: date) -> dict:
    """Return ``{slots, message}``; slots are generated from live schedules."""
    doctor = _doctor(db, doctor_id)
    if doctor is None:
        return {"slots": [], "message": "Doctor not found."}
    user = db.get(User, doctor.user_id)
    if user is None or not user.is_active:
        return {"slots": [], "message": "This doctor is no longer active."}
    if not doctor.is_available:
        return {"slots": [], "message": "This doctor is currently marked unavailable."}
    if _is_on_leave(db, doctor_id, day):
        return {"slots": [], "message": "The doctor is on leave on this date. Please choose another day."}
    if scheduling.holiday_on(db, day):
        return {"slots": [], "message": "The hospital is closed on this date. Please choose another day."}

    schedules = scheduling.doctor_schedules_for_date(db, doctor_id, day)
    if not schedules:
        return {"slots": [], "message": "This doctor has no working schedule for the selected date."}

    booked_counts = {
        row.slot_start: row.count
        for row in db.execute(
            select(Appointment.slot_start, func.count(Appointment.id).label("count"))
            .where(
                Appointment.doctor_id == doctor_id,
                Appointment.status.in_(ACTIVE_STATUSES),
                # Night shifts can spill into the following day, so include
                # both calendar days when counting booked slots.
                Appointment.slot_start >= datetime.combine(day, time.min),
                Appointment.slot_start < datetime.combine(day + timedelta(days=2), time.min),
            )
            .group_by(Appointment.slot_start)
        ).all()
    }

    now = scheduling.local_now()
    slots = []
    seen = set()
    for sched in schedules:
        # The helper returns the real window. On the day after a night shift
        # this starts on the previous evening, so clamp the cursor to 00:00
        # and keep only the early-morning spill slots.
        window_start, window_end = scheduling.schedule_window_for_date(day, sched)
        cursor = max(window_start, datetime.combine(day, time.min))
        duration = timedelta(minutes=sched.slot_minutes)
        break_window = scheduling.schedule_break_window_for_date(day, sched)
        while cursor + duration <= window_end:
            slot_end = cursor + duration
            if cursor in seen:
                cursor = slot_end
                continue
            seen.add(cursor)
            overlaps_break = bool(
                break_window and cursor < break_window[1] and break_window[0] < slot_end
            )
            if not overlaps_break:
                booked = booked_counts.get(cursor, 0)
                slots.append(
                    {
                        "slot_start": cursor,
                        "slot_end": slot_end,
                        "available": cursor > now and booked < sched.max_per_slot,
                        "booked": booked,
                        "capacity": sched.max_per_slot,
                        "shift": (sched.shift or "MORNING").upper(),
                    }
                )
            cursor = slot_end
    slots.sort(key=lambda s: s["slot_start"])
    message = None
    if not slots:
        message = "No appointment slots are configured for this date."
    elif not any(s["available"] for s in slots):
        message = "All appointment slots for this date are booked or have passed."
    return {"slots": slots, "message": message}


def book_appointment(
    db: Session,
    *,
    patient_id: int,
    doctor_id: int,
    department_id: int | None,
    slot_start: datetime,
    reason: str | None,
    is_follow_up: bool,
    request=None,
) -> Appointment:
    # Serialise all bookings for this doctor. The row lock is held until commit,
    # so two concurrent requests cannot both pass the capacity check.
    doctor = _doctor(db, doctor_id, locked=True)
    if doctor is None or not doctor.is_available:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Doctor not found."})
    user = db.get(User, doctor.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Doctor not found."})

    result = generate_slots(db, doctor_id, slot_start.date())
    match = next((s for s in result["slots"] if s["slot_start"] == slot_start), None)
    if match is None or not match["available"]:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_SLOT",
                "message": result["message"] or "Selected slot is not bookable for this doctor.",
            },
        )

    department_id = department_id or doctor.department_id
    if department_id is not None:
        department = db.get(Department, department_id)
        if department is None or not department.is_active:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_DEPARTMENT", "message": "Choose an active department."},
            )
        if doctor.department_id is not None and department_id != doctor.department_id:
            raise HTTPException(
                status_code=422,
                detail={"code": "DEPARTMENT_MISMATCH", "message": "Department does not match the doctor."},
            )

    appt = Appointment(
        appointment_id=new_id(db, "appointment"),
        patient_id=patient_id,
        doctor_id=doctor_id,
        department_id=department_id,
        slot_start=slot_start,
        status=AppointmentStatus.PENDING,
        reason=reason,
        is_follow_up=is_follow_up,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    log_audit(
        db,
        action="APPOINTMENT_BOOKED",
        entity="appointment",
        entity_id=appt.appointment_id,
        request=request,
    )
    return appt        