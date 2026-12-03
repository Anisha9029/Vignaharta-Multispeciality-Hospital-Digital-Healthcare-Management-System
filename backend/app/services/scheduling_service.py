"""Configurable doctor/nurse scheduling, leave and care-period eligibility.

All times are wall-clock hospital-local times (Asia/Kolkata by default) stored
as ``HH:MM`` strings. Night shifts that cross midnight are supported.
"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.clinical import DoctorLeave, DoctorSchedule
from app.db.models.scheduling import NurseLeave, NurseSchedule
from app.db.models.system import Holiday, SystemSetting
from app.db.models.users import DoctorProfile, NurseProfile, Role, User

DOCTOR_SHIFTS = {"MORNING", "EVENING", "NIGHT"}
NURSE_SHIFTS = {"MORNING", "EVENING", "NIGHT"}
SHIFT_DEFAULTS = {
    "MORNING": ("06:00", "14:00"),
    "EVENING": ("14:00", "22:00"),
    "NIGHT": ("22:00", "06:00"),
}


def hospital_tz() -> ZoneInfo:
    return ZoneInfo(settings.hospital_timezone)


def local_now() -> datetime:
    return datetime.now(hospital_tz()).replace(tzinfo=None)


def local_today() -> date:
    return local_now().date()


def parse_time(value: str) -> time:
    try:
        parts = str(value).split(":")
        return time(int(parts[0]), int(parts[1]))
    except (ValueError, IndexError, TypeError):
        raise HTTPException(status_code=422, detail={"code": "INVALID_TIME", "message": f"Invalid time '{value}'. Use HH:MM."})


def validate_time_order(start: str, end: str) -> None:
    if parse_time(start) == parse_time(end):
        raise HTTPException(status_code=422, detail={"code": "INVALID_TIME", "message": "Start and end times must differ."})


def crosses_midnight(start: str, end: str) -> bool:
    return parse_time(end) <= parse_time(start)


def shift_bounds(db: Session, shift: str) -> tuple[str, str]:
    """Admin-configurable shift times, falling back to hospital defaults."""
    key = shift.upper()
    if key not in SHIFT_DEFAULTS:
        raise HTTPException(status_code=422, detail={"code": "INVALID_SHIFT", "message": "Shift must be MORNING, EVENING or NIGHT."})
    values = {}
    for suffix in ("start", "end"):
        setting = db.execute(
            select(SystemSetting).where(SystemSetting.key == f"shift.{key.lower()}.{suffix}")
        ).scalar_one_or_none()
        values[suffix] = setting.value if setting else SHIFT_DEFAULTS[key][0 if suffix == "start" else 1]
    return values["start"], values["end"]


def all_shift_settings(db: Session) -> dict:
    return {name: dict(zip(("start_time", "end_time"), shift_bounds(db, name))) for name in SHIFT_DEFAULTS}


def set_shift_settings(db: Session, values: dict) -> dict:
    for shift, bounds in values.items():
        start, end = shift_bounds(db, shift)  # validates the name
        new_start = bounds.get("start_time", start)
        new_end = bounds.get("end_time", end)
        parse_time(new_start)
        parse_time(new_end)
        validate_time_order(new_start, new_end)
        for suffix, value in (("start", new_start), ("end", new_end)):
            key = f"shift.{shift.lower()}.{suffix}"
            row = db.execute(select(SystemSetting).where(SystemSetting.key == key)).scalar_one_or_none()
            if row is None:
                db.add(SystemSetting(key=key, value=value, group="shifts"))
            else:
                row.value = value
    db.commit()
    return all_shift_settings(db)


def _date_in_range(day: date, start: date | None, end: date | None) -> bool:
    return (start is None or day >= start) and (end is None or day <= end)


def _parse_date(value, field: str = "date") -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_DATE", "message": f"{field} must be a valid YYYY-MM-DD date."},
        )


def holiday_on(db: Session, day: date) -> Holiday | None:
    return db.execute(
        select(Holiday).where(
            Holiday.holiday_date == day,
            Holiday.is_active.is_(True),
        )
    ).scalar_one_or_none()


def list_holidays(db: Session, year: int | None = None) -> list[dict]:
    q = select(Holiday)
    if year is not None:
        q = q.where(Holiday.holiday_date >= date(year, 1, 1), Holiday.holiday_date <= date(year, 12, 31))
    rows = db.execute(q.order_by(Holiday.holiday_date)).scalars().all()
    return [
        {
            "id": h.id,
            "name": h.name,
            "holiday_date": h.holiday_date.isoformat(),
            "description": h.description,
            "is_active": bool(h.is_active),
        }
        for h in rows
    ]


def save_holiday(db: Session, data: dict, holiday_id: int | None = None) -> dict:
    row = db.get(Holiday, holiday_id) if holiday_id else None
    if holiday_id and row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Holiday not found."})
    default_active = bool(row.is_active) if row is not None else True
    day = _parse_date(data.get("holiday_date", row.holiday_date if row else None), "holiday_date")
    name = str(data.get("name", row.name if row else "") or "").strip()
    if day is None or not name:
        raise HTTPException(status_code=422, detail={"code": "INVALID_HOLIDAY", "message": "Name and date are required."})
    duplicate = db.execute(select(Holiday).where(Holiday.holiday_date == day)).scalar_one_or_none()
    if duplicate is not None and duplicate.id != (row.id if row else None):
        raise HTTPException(status_code=409, detail={"code": "HOLIDAY_CONFLICT", "message": "A holiday already exists on this date."})
    if row is None:
        row = Holiday()
        db.add(row)
    row.name = name
    row.holiday_date = day
    row.description = data.get("description", row.description if row else None)
    row.is_active = bool(data.get("is_active", default_active))
    row.created_by = data.get("created_by", row.created_by if row else None)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "name": row.name,
        "holiday_date": row.holiday_date.isoformat(),
        "description": row.description,
        "is_active": bool(row.is_active),
    }


def delete_holiday(db: Session, holiday_id: int) -> None:
    row = db.get(Holiday, holiday_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Holiday not found."})
    db.delete(row)
    db.commit()


def _ranges_overlap(first: tuple[date | None, date | None], second: tuple[date | None, date | None]) -> bool:
    """True when two open-ended validity ranges share at least one day."""
    a_start, a_end = first
    b_start, b_end = second
    return (a_end is None or b_start is None or a_end >= b_start) and (
        b_end is None or a_start is None or b_end >= a_start
    )


def _validate_break(start: str, end: str, break_start, break_end, shift_start: str, shift_end: str) -> tuple[str | None, str | None]:
    if bool(break_start) != bool(break_end):
        raise HTTPException(status_code=422, detail={"code": "INVALID_BREAK", "message": "Provide both break start and end times."})
    if not break_start or not break_end:
        return None, None
    parse_time(break_start)
    parse_time(break_end)
    shift_start_min, shift_end_min = _interval(shift_start, shift_end)
    break_start_min, break_end_min = _interval(break_start, break_end)
    if break_end_min <= shift_start_min:
        break_start_min += 1440
        break_end_min += 1440
    if not (shift_start_min <= break_start_min and break_end_min <= shift_end_min):
        raise HTTPException(status_code=422, detail={"code": "INVALID_BREAK", "message": "Break must fall inside the shift."})
    return str(break_start), str(break_end)


def _validate_leave_overlap(
    db: Session,
    model,
    staff_field: str,
    staff_id: int,
    start: date,
    end: date,
    exclude_id: int | None = None,
) -> None:
    column = getattr(model, staff_field)
    rows = db.execute(
        select(model).where(column == staff_id, model.is_active.is_(True))
    ).scalars().all()
    for row in rows:
        if exclude_id is not None and row.id == exclude_id:
            continue
        if row.start_date <= end and start <= row.end_date:
            raise HTTPException(
                status_code=409,
                detail={"code": "LEAVE_CONFLICT", "message": "Leave overlaps an existing active leave period."},
            )


def _interval(start: str, end: str) -> tuple[int, int]:
    s = parse_time(start)
    e = parse_time(end)
    minutes = lambda t: t.hour * 60 + t.minute
    end_minutes = minutes(e) + (1440 if e <= s else 0)
    return minutes(s), end_minutes


def intervals_overlap(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def _interval_relative_to_weekday(
    start: str, end: str, schedule_weekday: int, reference_weekday: int
) -> tuple[int, int] | None:
    """Shift a schedule interval onto ``reference_weekday``'s timeline.

    Night shifts that cross midnight can overlap a shift defined on the
    previous or following weekday. Returning ``None`` means the two definitions
    can never share a real moment.
    """
    interval = _interval(start, end)
    if schedule_weekday == reference_weekday:
        return interval
    delta = (schedule_weekday - reference_weekday) % 7
    if crosses_midnight(start, end) and delta == 6:  # previous weekday night shift
        return interval[0] - 1440, interval[1] - 1440
    if delta == 1:  # following weekday shift, possibly spilling into our night
        return interval[0] + 1440, interval[1] + 1440
    return None


def _schedule_windows_conflict(
    start_a: str,
    end_a: str,
    weekday_a: int,
    start_b: str,
    end_b: str,
    weekday_b: int,
) -> bool:
    """True when two weekly shift definitions overlap in real time."""
    for reference_weekday in (weekday_a, (weekday_a - 1) % 7):
        a = _interval_relative_to_weekday(start_a, end_a, weekday_a, reference_weekday)
        b = _interval_relative_to_weekday(start_b, end_b, weekday_b, reference_weekday)
        if a is not None and b is not None and intervals_overlap(a, b):
            return True
    return False


def _active_schedule_dates(sched, day: date) -> bool:
    return bool(sched.is_active) and _date_in_range(day, sched.valid_from, sched.valid_until)


def doctor_schedules_for_date(db: Session, doctor_id: int, day: date) -> list:
    """All active doctor schedules covering ``day`` (including previous-night spill)."""
    rows = db.execute(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor_id, DoctorSchedule.is_active.is_(True)
        )
    ).scalars().all()
    result = []
    for sched in rows:
        if sched.weekday == day.weekday() and _date_in_range(day, sched.valid_from, sched.valid_until):
            result.append(sched)
        elif crosses_midnight(sched.start_time, sched.end_time):
            previous = day - timedelta(days=1)
            if sched.weekday == previous.weekday() and _date_in_range(previous, sched.valid_from, sched.valid_until):
                result.append(sched)
    return result


def doctor_has_schedule_on(db: Session, doctor_id: int, day: date) -> bool:
    return bool(doctor_schedules_for_date(db, doctor_id, day))


def schedule_window_for_date(day: date, sched) -> tuple[datetime, datetime]:
    """Real datetime window of a schedule as seen on ``day``.

    A night schedule (22:00-06:00) selected on the following calendar day
    contributes only its 00:00-06:00 spill, so its window must start on the
    previous day.
    """
    start_day = day
    if crosses_midnight(sched.start_time, sched.end_time) and sched.weekday != day.weekday():
        start_day = day - timedelta(days=1)
    start = datetime.combine(start_day, parse_time(sched.start_time))
    end = datetime.combine(start_day, parse_time(sched.end_time))
    if crosses_midnight(sched.start_time, sched.end_time):
        end += timedelta(days=1)
    return start, end


def schedule_break_window_for_date(day: date, sched) -> tuple[datetime, datetime] | None:
    """Break window aligned to the real (possibly previous-day) shift window."""
    if not sched.break_start or not sched.break_end:
        return None
    shift_start, _ = schedule_window_for_date(day, sched)
    break_day = shift_start.date()
    start = datetime.combine(break_day, parse_time(sched.break_start))
    end = datetime.combine(break_day, parse_time(sched.break_end))
    if end <= shift_start:
        start += timedelta(days=1)
        end += timedelta(days=1)
    elif crosses_midnight(sched.break_start, sched.break_end):
        end += timedelta(days=1)
    return start, end


def serialize_doctor_schedule(s: DoctorSchedule) -> dict:
    return {
        "id": s.id,
        "doctor_id": s.doctor_id,
        "weekday": s.weekday,
        "shift": s.shift,
        "start_time": s.start_time,
        "end_time": s.end_time,
        "break_start": s.break_start,
        "break_end": s.break_end,
        "slot_minutes": s.slot_minutes,
        "max_per_slot": s.max_per_slot,
        "is_active": s.is_active,
        "valid_from": s.valid_from.isoformat() if s.valid_from else None,
        "valid_until": s.valid_until.isoformat() if s.valid_until else None,
    }


def serialize_nurse_schedule(s: NurseSchedule) -> dict:
    return {
        "id": s.id,
        "nurse_id": s.nurse_id,
        "weekday": s.weekday,
        "shift": s.shift,
        "start_time": s.start_time,
        "end_time": s.end_time,
        "ward": s.ward,
        "break_start": s.break_start,
        "break_end": s.break_end,
        "max_patients": s.max_patients,
        "is_active": s.is_active,
        "valid_from": s.valid_from.isoformat() if s.valid_from else None,
        "valid_until": s.valid_until.isoformat() if s.valid_until else None,
    }


# ---------------------------------------------------------------------------
# Doctor schedules
# ---------------------------------------------------------------------------


def list_doctor_schedules(db: Session, doctor_id: int | None = None) -> list[dict]:
    q = select(DoctorSchedule)
    if doctor_id is not None:
        q = q.where(DoctorSchedule.doctor_id == doctor_id)
    rows = db.execute(q.order_by(DoctorSchedule.doctor_id, DoctorSchedule.weekday, DoctorSchedule.start_time)).scalars().all()
    return [serialize_doctor_schedule(s) for s in rows]


def _check_doctor_overlap(
    db: Session,
    doctor_id: int,
    weekday: int,
    start: str,
    end: str,
    valid_from: date | None,
    valid_until: date | None,
    exclude: int | None,
) -> None:
    rows = db.execute(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.is_active.is_(True),
        )
    ).scalars().all()
    for row in rows:
        if exclude is not None and row.id == exclude:
            continue
        if not _ranges_overlap((row.valid_from, row.valid_until), (valid_from, valid_until)):
            continue
        if _schedule_windows_conflict(
            start, end, weekday, row.start_time, row.end_time, row.weekday
        ):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "SCHEDULE_CONFLICT",
                    "message": f"Overlaps an existing {row.start_time}-{row.end_time} schedule on weekday {weekday}.",
                },
            )


def save_doctor_schedule(db: Session, data: dict, schedule_id: int | None = None) -> dict:
    row = db.get(DoctorSchedule, schedule_id) if schedule_id else None
    if schedule_id and row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Schedule not found."})
    doctor_id = int(data.get("doctor_id") or (row.doctor_id if row else 0))
    doctor = db.get(DoctorProfile, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Doctor not found."})
    account = db.get(User, doctor.user_id)
    active = bool(data.get("is_active", row.is_active if row else True))
    if active and (account is None or not account.is_active):
        raise HTTPException(status_code=422, detail={"code": "DOCTOR_INACTIVE", "message": "An inactive doctor cannot be assigned a schedule."})

    weekday = int(data.get("weekday", row.weekday if row else 0))
    if not 0 <= weekday <= 6:
        raise HTTPException(status_code=422, detail={"code": "INVALID_WEEKDAY", "message": "Weekday must be 0 (Monday) to 6 (Sunday)."})
    shift = (data.get("shift") or (row.shift if row else None) or "MORNING").upper()
    default_start, default_end = shift_bounds(db, shift)
    start = data.get("start_time") or (row.start_time if row else default_start)
    end = data.get("end_time") or (row.end_time if row else default_end)
    parse_time(start)
    parse_time(end)
    validate_time_order(start, end)
    break_start = data.get("break_start", row.break_start if row else None) or None
    break_end = data.get("break_end", row.break_end if row else None) or None
    break_start, break_end = _validate_break(start, end, break_start, break_end, start, end)
    slot_minutes = int(data.get("slot_minutes", row.slot_minutes if row else 20))
    if slot_minutes < 5 or slot_minutes > 240:
        raise HTTPException(status_code=422, detail={"code": "INVALID_DURATION", "message": "Appointment duration must be 5-240 minutes."})
    max_per_slot = int(data.get("max_per_slot", row.max_per_slot if row else 1))
    if max_per_slot < 1:
        raise HTTPException(status_code=422, detail={"code": "INVALID_CAPACITY", "message": "Maximum appointments per slot must be at least 1."})
    valid_from = _parse_date(data.get("valid_from", row.valid_from if row else None), "valid_from")
    valid_until = _parse_date(data.get("valid_until", row.valid_until if row else None), "valid_until")
    if valid_from and valid_until and valid_from > valid_until:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "valid_from must not be after valid_until."})

    if active:
        _check_doctor_overlap(
            db, doctor_id, weekday, start, end, valid_from, valid_until, row.id if row else None
        )

    if row is None:
        row = DoctorSchedule(doctor_id=doctor_id)
        db.add(row)
    row.weekday = weekday
    row.shift = shift
    row.start_time = start
    row.end_time = end
    row.break_start = break_start
    row.break_end = break_end
    row.slot_minutes = slot_minutes
    row.max_per_slot = max_per_slot
    row.is_active = active
    row.valid_from = valid_from
    row.valid_until = valid_until
    db.commit()
    db.refresh(row)
    return serialize_doctor_schedule(row)


def delete_doctor_schedule(db: Session, schedule_id: int) -> None:
    row = db.get(DoctorSchedule, schedule_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Schedule not found."})
    db.delete(row)
    db.commit()


def set_doctor_availability(db: Session, doctor_id: int, available: bool) -> dict:
    doctor = db.get(DoctorProfile, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Doctor not found."})
    doctor.is_available = available
    db.commit()
    return {"doctor_id": doctor_id, "is_available": available}


def _serialize_leave(row) -> dict:
    return {
        "id": row.id,
        "staff_id": row.doctor_id if hasattr(row, "doctor_id") else row.nurse_id,
        "start_date": row.start_date.isoformat(),
        "end_date": row.end_date.isoformat(),
        "reason": row.reason,
        "is_active": bool(row.is_active),
        "created_at": row.created_at.isoformat() if getattr(row, "created_at", None) else None,
    }


def list_doctor_leaves(db: Session, doctor_id: int | None = None, active_only: bool = False) -> list[dict]:
    q = select(DoctorLeave)
    if doctor_id is not None:
        q = q.where(DoctorLeave.doctor_id == doctor_id)
    if active_only:
        q = q.where(DoctorLeave.is_active.is_(True))
    rows = db.execute(q.order_by(DoctorLeave.start_date)).scalars().all()
    result = []
    for r in rows:
        item = _serialize_leave(r)
        item["doctor_id"] = r.doctor_id
        result.append(item)
    return result


def save_doctor_leave(db: Session, data: dict, leave_id: int | None = None) -> dict:
    """Create or update leave. Inactive leave stays in history and stops blocking slots."""
    row = db.get(DoctorLeave, leave_id) if leave_id else None
    if leave_id and row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found."})
    doctor_id = int(data.get("doctor_id") or (row.doctor_id if row else 0))
    doctor = db.get(DoctorProfile, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Doctor not found."})
    account = db.get(User, doctor.user_id)
    if account is None or not account.is_active:
        raise HTTPException(status_code=422, detail={"code": "DOCTOR_INACTIVE", "message": "Cannot record leave for an inactive doctor."})
    start = _parse_date(data.get("start_date", row.start_date if row else None), "start_date")
    end = _parse_date(data.get("end_date", row.end_date if row else None), "end_date")
    if start is None or end is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "Start and end dates are required."})
    if start > end:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "Start date must not be after end date."})
    is_active = bool(data.get("is_active", row.is_active if row else True))
    if is_active:
        _validate_leave_overlap(
            db, DoctorLeave, "doctor_id", doctor_id, start, end, row.id if row else None
        )
    if row is None:
        row = DoctorLeave(doctor_id=doctor_id)
        db.add(row)
    row.doctor_id = doctor_id
    row.start_date = start
    row.end_date = end
    row.reason = data.get("reason", row.reason if row else None)
    row.is_active = is_active
    db.commit()
    db.refresh(row)
    item = _serialize_leave(row)
    item["doctor_id"] = row.doctor_id
    return item


def delete_doctor_leave(db: Session, leave_id: int) -> None:
    """Legacy hard delete retained for compatibility; prefer deactivating."""
    row = db.get(DoctorLeave, leave_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found."})
    db.delete(row)
    db.commit()


# ---------------------------------------------------------------------------
# Nurse schedules
# ---------------------------------------------------------------------------


def list_nurse_schedules(db: Session, nurse_id: int | None = None) -> list[dict]:
    q = select(NurseSchedule)
    if nurse_id is not None:
        q = q.where(NurseSchedule.nurse_id == nurse_id)
    rows = db.execute(q.order_by(NurseSchedule.nurse_id, NurseSchedule.weekday, NurseSchedule.start_time)).scalars().all()
    return [serialize_nurse_schedule(s) for s in rows]


def _check_nurse_overlap(
    db: Session,
    nurse_id: int,
    weekday: int,
    start: str,
    end: str,
    valid_from: date | None,
    valid_until: date | None,
    exclude: int | None,
) -> None:
    rows = db.execute(
        select(NurseSchedule).where(
            NurseSchedule.nurse_id == nurse_id,
            NurseSchedule.is_active.is_(True),
        )
    ).scalars().all()
    for row in rows:
        if exclude is not None and row.id == exclude:
            continue
        if not _ranges_overlap((row.valid_from, row.valid_until), (valid_from, valid_until)):
            continue
        if _schedule_windows_conflict(
            start, end, weekday, row.start_time, row.end_time, row.weekday
        ):
            raise HTTPException(
                status_code=409,
                detail={"code": "SCHEDULE_CONFLICT", "message": f"Nurse already has a {row.start_time}-{row.end_time} shift on weekday {weekday}."},
            )


def save_nurse_schedule(db: Session, data: dict, schedule_id: int | None = None) -> dict:
    row = db.get(NurseSchedule, schedule_id) if schedule_id else None
    if schedule_id and row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Schedule not found."})
    nurse_id = int(data.get("nurse_id") or (row.nurse_id if row else 0))
    nurse = db.get(NurseProfile, nurse_id)
    if nurse is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Nurse not found."})
    user = db.get(User, nurse.user_id)
    active = bool(data.get("is_active", row.is_active if row else True))
    if active and (user is None or not user.is_active):
        raise HTTPException(status_code=422, detail={"code": "NURSE_INACTIVE", "message": "An inactive nurse cannot be assigned a shift."})
    weekday = int(data.get("weekday", row.weekday if row else 0))
    if not 0 <= weekday <= 6:
        raise HTTPException(status_code=422, detail={"code": "INVALID_WEEKDAY", "message": "Weekday must be 0 (Monday) to 6 (Sunday)."})
    shift = (data.get("shift") or (row.shift if row else "MORNING")).upper()
    default_start, default_end = shift_bounds(db, shift)
    start = data.get("start_time") or (row.start_time if row else default_start)
    end = data.get("end_time") or (row.end_time if row else default_end)
    parse_time(start)
    parse_time(end)
    validate_time_order(start, end)
    break_start = data.get("break_start", row.break_start if row else None) or None
    break_end = data.get("break_end", row.break_end if row else None) or None
    break_start, break_end = _validate_break(start, end, break_start, break_end, start, end)
    max_patients = int(data.get("max_patients", row.max_patients if row else 5))
    if max_patients < 1:
        raise HTTPException(status_code=422, detail={"code": "INVALID_CAPACITY", "message": "Maximum patient workload must be at least 1."})
    valid_from = _parse_date(data.get("valid_from", row.valid_from if row else None), "valid_from")
    valid_until = _parse_date(data.get("valid_until", row.valid_until if row else None), "valid_until")
    if valid_from and valid_until and valid_from > valid_until:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "valid_from must not be after valid_until."})
    if active:
        _check_nurse_overlap(
            db, nurse_id, weekday, start, end, valid_from, valid_until, row.id if row else None
        )
    if row is None:
        row = NurseSchedule(nurse_id=nurse_id)
        db.add(row)
    row.nurse_id = nurse_id
    row.weekday = weekday
    row.shift = shift
    row.start_time = start
    row.end_time = end
    row.ward = data.get("ward", row.ward if row else nurse.ward)
    row.break_start = break_start
    row.break_end = break_end
    row.max_patients = max_patients
    row.is_active = active
    row.valid_from = valid_from
    row.valid_until = valid_until
    db.commit()
    db.refresh(row)
    return serialize_nurse_schedule(row)


def delete_nurse_schedule(db: Session, schedule_id: int) -> None:
    row = db.get(NurseSchedule, schedule_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Schedule not found."})
    db.delete(row)
    db.commit()


def list_nurse_leaves(db: Session, nurse_id: int | None = None, active_only: bool = False) -> list[dict]:
    q = select(NurseLeave)
    if nurse_id is not None:
        q = q.where(NurseLeave.nurse_id == nurse_id)
    if active_only:
        q = q.where(NurseLeave.is_active.is_(True))
    rows = db.execute(q.order_by(NurseLeave.start_date)).scalars().all()
    result = []
    for r in rows:
        item = _serialize_leave(r)
        item["nurse_id"] = r.nurse_id
        result.append(item)
    return result


def save_nurse_leave(db: Session, data: dict, leave_id: int | None = None) -> dict:
    row = db.get(NurseLeave, leave_id) if leave_id else None
    if leave_id and row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found."})
    nurse_id = int(data.get("nurse_id") or (row.nurse_id if row else 0))
    nurse = db.get(NurseProfile, nurse_id)
    if nurse is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Nurse not found."})
    account = db.get(User, nurse.user_id)
    if account is None or not account.is_active:
        raise HTTPException(status_code=422, detail={"code": "NURSE_INACTIVE", "message": "Cannot record leave for an inactive nurse."})
    start = _parse_date(data.get("start_date", row.start_date if row else None), "start_date")
    end = _parse_date(data.get("end_date", row.end_date if row else None), "end_date")
    if start is None or end is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "Start and end dates are required."})
    if start > end:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RANGE", "message": "Start date must not be after end date."})
    is_active = bool(data.get("is_active", row.is_active if row else True))
    if is_active:
        _validate_leave_overlap(
            db, NurseLeave, "nurse_id", nurse_id, start, end, row.id if row else None
        )
    if row is None:
        row = NurseLeave(nurse_id=nurse_id)
        db.add(row)
    row.nurse_id = nurse_id
    row.start_date = start
    row.end_date = end
    row.reason = data.get("reason", row.reason if row else None)
    row.is_active = is_active
    db.commit()
    db.refresh(row)
    item = _serialize_leave(row)
    item["nurse_id"] = row.nurse_id
    return item


def delete_nurse_leave(db: Session, leave_id: int) -> None:
    """Legacy hard delete retained for compatibility; prefer deactivating."""
    row = db.get(NurseLeave, leave_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Leave not found."})
    db.delete(row)
    db.commit()


def nurse_schedules_for_date(db: Session, nurse_id: int, day: date) -> list:
    rows = db.execute(
        select(NurseSchedule).where(NurseSchedule.nurse_id == nurse_id, NurseSchedule.is_active.is_(True))
    ).scalars().all()
    result = []
    for sched in rows:
        if sched.weekday == day.weekday() and _date_in_range(day, sched.valid_from, sched.valid_until):
            result.append(sched)
        elif crosses_midnight(sched.start_time, sched.end_time):
            previous = day - timedelta(days=1)
            if sched.weekday == previous.weekday() and _date_in_range(previous, sched.valid_from, sched.valid_until):
                result.append(sched)
    return result


def nurse_on_leave(db: Session, nurse_id: int, day: date) -> bool:
    return db.execute(
        select(NurseLeave.id).where(
            NurseLeave.nurse_id == nurse_id,
            NurseLeave.is_active.is_(True),
            NurseLeave.start_date <= day,
            NurseLeave.end_date >= day,
        )
    ).first() is not None


def nurses_for_care_period(db: Session, start: datetime, end: datetime, exclude_assignment_id: int | None = None) -> list[dict]:
    """Nurses whose active working schedule overlaps the required care period."""
    from app.db.models.clinical import PatientAssignment

    if end <= start:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PERIOD", "message": "End time must be after start time."})
    rows = db.execute(
        select(NurseProfile, User)
        .join(User, NurseProfile.user_id == User.id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    out = []
    for nurse, user in rows:
        schedules = []
        day = start.date()
        for offset in (-1, 0, 1):
            for sched in nurse_schedules_for_date(db, nurse.id, day + timedelta(days=offset)):
                s_start = datetime.combine(day + timedelta(days=offset), parse_time(sched.start_time))
                s_end = datetime.combine(day + timedelta(days=offset), parse_time(sched.end_time))
                if crosses_midnight(sched.start_time, sched.end_time):
                    s_end += timedelta(days=1)
                break_window = schedule_break_window_for_date(day + timedelta(days=offset), sched)
                in_break = bool(
                    break_window and break_window[0] < end and start < break_window[1]
                )
                if s_start < end and start < s_end and not in_break:
                    schedules.append(sched)
        leave_days = (end.date() - start.date()).days + 1
        on_leave = any(
            nurse_on_leave(db, nurse.id, start.date() + timedelta(days=offset))
            for offset in range(max(1, leave_days))
        )
        if not schedules or on_leave:
            continue
        workload = db.execute(
            select(PatientAssignment).where(
                PatientAssignment.nurse_id == nurse.id,
                PatientAssignment.status == "Active",
                PatientAssignment.assignment_date == start.date(),
                PatientAssignment.id != exclude_assignment_id,
            )
        ).scalars().all()
        capacity = min(s.max_patients for s in schedules)
        if len(workload) >= capacity:
            continue
        out.append(
            {
                "id": nurse.id,
                "nurse_id": nurse.nurse_id,
                "full_name": user.full_name,
                "username": user.username,
                "is_active": user.is_active,
                "ward": schedules[0].ward or nurse.ward,
                "shift": schedules[0].shift,
                "start_time": schedules[0].start_time,
                "end_time": schedules[0].end_time,
                "max_patients": capacity,
                "current_workload": len(workload),
                "existing_assignments": [
                    {"patient_id": a.patient_id, "start_time": a.start_time, "end_time": a.end_time, "shift": a.shift}
                    for a in workload
                ],
                "available_period": f"{schedules[0].start_time}-{schedules[0].end_time}",
            }
        )
    return out


def calendar_entries(db: Session, start: date, end: date) -> list[dict]:
    """Flatten doctor/nurse schedules into calendar events for a date range."""
    if (end - start).days > 62:
        raise HTTPException(status_code=422, detail={"code": "RANGE_TOO_LARGE", "message": "Calendar range must be at most 63 days."})
    entries = []
    for doctor, user in db.execute(
        select(DoctorProfile, User)
        .join(User, DoctorProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    ).all():
        for sched in db.execute(select(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor.id, DoctorSchedule.is_active.is_(True))).scalars().all():
            day = start
            while day <= end:
                if sched.weekday == day.weekday() and _date_in_range(day, sched.valid_from, sched.valid_until):
                    entries.append({
                        "date": day.isoformat(), "type": "DOCTOR", "staff_id": doctor.id,
                        "staff_name": user.full_name, "shift": sched.shift or "MORNING",
                        "start_time": sched.start_time, "end_time": sched.end_time,
                    })
                day += timedelta(days=1)
    for nurse, user in db.execute(
        select(NurseProfile, User)
        .join(User, NurseProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    ).all():
        for sched in db.execute(select(NurseSchedule).where(NurseSchedule.nurse_id == nurse.id, NurseSchedule.is_active.is_(True))).scalars().all():
            day = start
            while day <= end:
                if sched.weekday == day.weekday() and _date_in_range(day, sched.valid_from, sched.valid_until):
                    entries.append({
                        "date": day.isoformat(), "type": "NURSE", "staff_id": nurse.id,
                        "staff_name": user.full_name, "shift": sched.shift,
                        "start_time": sched.start_time, "end_time": sched.end_time, "ward": sched.ward,
                    })
                day += timedelta(days=1)
    for leave in db.execute(
        select(DoctorLeave).where(
            DoctorLeave.is_active.is_(True),
            DoctorLeave.start_date <= end,
            DoctorLeave.end_date >= start,
        )
    ).scalars().all():
        entries.append({"date": max(leave.start_date, start).isoformat(), "end_date": min(leave.end_date, end).isoformat(), "type": "DOCTOR_LEAVE", "staff_id": leave.doctor_id, "reason": leave.reason})
    for leave in db.execute(
        select(NurseLeave).where(
            NurseLeave.is_active.is_(True),
            NurseLeave.start_date <= end,
            NurseLeave.end_date >= start,
        )
    ).scalars().all():
        entries.append({"date": max(leave.start_date, start).isoformat(), "end_date": min(leave.end_date, end).isoformat(), "type": "NURSE_LEAVE", "staff_id": leave.nurse_id, "reason": leave.reason})
    for holiday in db.execute(
        select(Holiday).where(
            Holiday.is_active.is_(True),
            Holiday.holiday_date >= start,
            Holiday.holiday_date <= end,
        )
    ).scalars().all():
        entries.append({
            "date": holiday.holiday_date.isoformat(),
            "type": "HOLIDAY",
            "name": holiday.name,
            "description": holiday.description,
        })
    return sorted(entries, key=lambda e: (e["date"], e["type"]))
