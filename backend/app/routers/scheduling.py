"""Admin doctor/nurse schedule management, leave, shift configuration and calendar."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import require_roles
from app.db.models.users import DoctorProfile, NurseProfile, Role, User
from app.db.session import get_db
from app.services import scheduling_service as scheduling

router = APIRouter(prefix="/admin", tags=["admin-scheduling"])
nurse_router = APIRouter(prefix="/nurse", tags=["nurse-scheduling"])
staff_router = APIRouter(prefix="/staff", tags=["staff-scheduling"])
admin_only = require_roles(Role.ADMIN)
staff_only = require_roles(Role.DOCTOR, Role.NURSE)


def _audit(db: Session, request: Request, user: User, action: str, entity: str, entity_id, detail: str = "") -> None:
    log_audit(db, action=action, user_id=user.id, user_role=user.role.value,
              entity=entity, entity_id=str(entity_id), detail=detail[:200], request=request)


# ---------------------------------------------------------------------------
# Shift configuration
# ---------------------------------------------------------------------------


@router.get("/shift-settings")
def get_shift_settings(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.all_shift_settings(db)


@router.put("/shift-settings")
def put_shift_settings(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    result = scheduling.set_shift_settings(db, body)
    _audit(db, request, user, "SHIFT_SETTINGS_UPDATED", "settings", "shifts")
    return result


# ---------------------------------------------------------------------------
# Doctor schedules and leave
# ---------------------------------------------------------------------------


@router.get("/doctor-schedules")
def doctor_schedules(doctor_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.list_doctor_schedules(db, doctor_id)


@router.post("/doctor-schedules", status_code=201)
def create_doctor_schedule(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_doctor_schedule(db, body)
    _audit(db, request, user, "DOCTOR_SCHEDULE_CREATED", "doctor_schedule", row["id"])
    return row


@router.put("/doctor-schedules/{schedule_id}")
def update_doctor_schedule(schedule_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_doctor_schedule(db, body, schedule_id)
    _audit(db, request, user, "DOCTOR_SCHEDULE_UPDATED", "doctor_schedule", schedule_id)
    return row


@router.delete("/doctor-schedules/{schedule_id}", status_code=204)
def delete_doctor_schedule(schedule_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    scheduling.delete_doctor_schedule(db, schedule_id)
    _audit(db, request, user, "DOCTOR_SCHEDULE_DELETED", "doctor_schedule", schedule_id)
    return None


@router.patch("/doctors/{doctor_id}/availability")
def doctor_availability(doctor_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    result = scheduling.set_doctor_availability(db, doctor_id, bool(body.get("is_available")))
    _audit(db, request, user, "DOCTOR_AVAILABILITY", "doctor", doctor_id, str(result["is_available"]))
    return result


@router.get("/doctor-leaves")
def doctor_leaves(doctor_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.list_doctor_leaves(db, doctor_id)


@router.post("/doctor-leaves", status_code=201)
def create_doctor_leave(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_doctor_leave(db, body)
    _audit(db, request, user, "DOCTOR_LEAVE_CREATED", "doctor_leave", row["id"], row["start_date"])
    return row


@router.put("/doctor-leaves/{leave_id}")
def update_doctor_leave(leave_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_doctor_leave(db, body, leave_id)
    _audit(db, request, user, "DOCTOR_LEAVE_UPDATED", "doctor_leave", leave_id, row["start_date"])
    return row


@router.delete("/doctor-leaves/{leave_id}", status_code=204)
def delete_doctor_leave(leave_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    scheduling.delete_doctor_leave(db, leave_id)
    _audit(db, request, user, "DOCTOR_LEAVE_DELETED", "doctor_leave", leave_id)
    return None


# ---------------------------------------------------------------------------
# Nurse schedules and leave
# ---------------------------------------------------------------------------


@router.get("/nurse-schedules")
def nurse_schedules(nurse_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.list_nurse_schedules(db, nurse_id)


@router.post("/nurse-schedules", status_code=201)
def create_nurse_schedule(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_nurse_schedule(db, body)
    _audit(db, request, user, "NURSE_SCHEDULE_CREATED", "nurse_schedule", row["id"])
    return row


@router.put("/nurse-schedules/{schedule_id}")
def update_nurse_schedule(schedule_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_nurse_schedule(db, body, schedule_id)
    _audit(db, request, user, "NURSE_SCHEDULE_UPDATED", "nurse_schedule", schedule_id)
    return row


@router.delete("/nurse-schedules/{schedule_id}", status_code=204)
def delete_nurse_schedule(schedule_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    scheduling.delete_nurse_schedule(db, schedule_id)
    _audit(db, request, user, "NURSE_SCHEDULE_DELETED", "nurse_schedule", schedule_id)
    return None


@router.get("/nurse-leaves")
def nurse_leaves(nurse_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.list_nurse_leaves(db, nurse_id)


@router.post("/nurse-leaves", status_code=201)
def create_nurse_leave(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_nurse_leave(db, body)
    _audit(db, request, user, "NURSE_LEAVE_CREATED", "nurse_leave", row["id"], row["start_date"])
    return row


@router.put("/nurse-leaves/{leave_id}")
def update_nurse_leave(leave_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_nurse_leave(db, body, leave_id)
    _audit(db, request, user, "NURSE_LEAVE_UPDATED", "nurse_leave", leave_id, row["start_date"])
    return row


@router.delete("/nurse-leaves/{leave_id}", status_code=204)
def delete_nurse_leave(leave_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    scheduling.delete_nurse_leave(db, leave_id)
    _audit(db, request, user, "NURSE_LEAVE_DELETED", "nurse_leave", leave_id)
    return None


# ---------------------------------------------------------------------------
# Hospital holidays
# ---------------------------------------------------------------------------


@router.get("/holidays")
def holidays(year: int | None = None, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.list_holidays(db, year)


@router.post("/holidays", status_code=201)
def create_holiday(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_holiday(db, {**body, "created_by": user.id})
    _audit(db, request, user, "HOLIDAY_CREATED", "holiday", row["id"], row["holiday_date"])
    return row


@router.put("/holidays/{holiday_id}")
def update_holiday(holiday_id: int, body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    row = scheduling.save_holiday(db, body, holiday_id)
    _audit(db, request, user, "HOLIDAY_UPDATED", "holiday", holiday_id, row["holiday_date"])
    return row


@router.delete("/holidays/{holiday_id}", status_code=204)
def delete_holiday(holiday_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    scheduling.delete_holiday(db, holiday_id)
    _audit(db, request, user, "HOLIDAY_DELETED", "holiday", holiday_id)
    return None


@staff_router.get("/my-schedule")
def my_schedule(
    year: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(staff_only),
):
    """Doctor/nurse-scoped leave history plus hospital holidays.

    Staff can see their own leave records and all hospital holidays, without
    needing admin access to the scheduling endpoints.
    """
    if user.role == Role.DOCTOR:
        profile = db.execute(
            select(DoctorProfile).where(DoctorProfile.user_id == user.id)
        ).scalar_one_or_none()
        if profile is None:
            raise HTTPException(status_code=404, detail={"code": "DOCTOR_PROFILE_MISSING", "message": "Doctor profile not found."})
        leaves = scheduling.list_doctor_leaves(db, profile.id)
    else:
        profile = db.execute(
            select(NurseProfile).where(NurseProfile.user_id == user.id)
        ).scalar_one_or_none()
        if profile is None:
            raise HTTPException(status_code=404, detail={"code": "NURSE_PROFILE_MISSING", "message": "Nurse profile not found."})
        leaves = scheduling.list_nurse_leaves(db, profile.id)

    return {
        "role": user.role.value,
        "staff_id": profile.doctor_id if user.role == Role.DOCTOR else profile.nurse_id,
        "leaves": leaves,
        "holidays": scheduling.list_holidays(db, year),
    }


# ---------------------------------------------------------------------------
# Calendar and eligibility
# ---------------------------------------------------------------------------


@router.get("/calendar")
def calendar(start: date, end: date, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    return scheduling.calendar_entries(db, start, end)


@router.get("/nurse-eligibility")
def nurse_eligibility(
    start: datetime,
    end: datetime,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN, Role.DOCTOR)),
):
    """Nurses whose working hours overlap a care period (doctor/admin only)."""
    return scheduling.nurses_for_care_period(db, start, end)


@nurse_router.get("/my-schedule")
def my_nurse_schedule(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.NURSE))):
    """Assigned shift and weekly working schedule for the logged-in nurse."""
    nurse = user.nurse
    if nurse is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Nurse profile not found."})
    today = scheduling.local_today()
    on_leave = scheduling.nurse_on_leave(db, nurse.id, today)
    return {
        "nurse_id": nurse.nurse_id,
        "full_name": user.full_name,
        "ward": nurse.ward,
        "default_shift": nurse.shift,
        "today": today.isoformat(),
        "on_leave_today": on_leave,
        "schedules": scheduling.list_nurse_schedules(db, nurse.id),
        "leaves": scheduling.list_nurse_leaves(db, nurse.id),
    }
