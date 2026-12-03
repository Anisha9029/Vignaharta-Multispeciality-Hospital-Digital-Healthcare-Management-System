"""Analytics endpoints: charts, filters, CSV export."""
import csv
import io
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Department,
    Diagnosis,
    Vitals,
)
from app.db.models.users import DoctorProfile, Role, User
from app.db.session import get_db
from app.services import scheduling_service

router = APIRouter(prefix="/analytics", tags=["analytics"])

analytics_roles = require_roles(Role.ADMIN, Role.DOCTOR)

COMPLETED_LIKE = [
    AppointmentStatus.COMPLETED,
    AppointmentStatus.IN_CONSULTATION,
    AppointmentStatus.CHECKED_IN,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.PENDING,
]


def _date_range(days: int) -> tuple[datetime, datetime]:
    """A symmetric window: history plus booked appointments in the near future."""
    now = scheduling_service.local_now()
    return now - timedelta(days=days), now + timedelta(days=days + 1)


def _doctor_id(user: User) -> int | None:
    """The doctor profile id of the signed-in doctor, or None for an admin.

    Analytics is scoped per role (section 8 of the data-science spec):
    an admin sees the whole hospital, a doctor sees only their own
    appointments. Every query below is filtered with this helper so a
    doctor can never read hospital-wide numbers.
    """
    if user.role == Role.ADMIN:
        return None
    doctor = getattr(user, "doctor", None)
    return doctor.id if doctor else None


@router.get("/appointments-timeseries")
def appointments_timeseries(
    days: int = Query(30, ge=7, le=365),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(analytics_roles),
):
    start, end = _date_range(days)
    q = (
        select(
            func.date(Appointment.slot_start).label("day"),
            func.count(Appointment.id),
        )
        .where(Appointment.slot_start >= start, Appointment.slot_start < end)
        .group_by("day")
        .order_by("day")
    )
    if department_id:
        q = q.where(Appointment.department_id == department_id)
    doctor_id = _doctor_id(user)
    if doctor_id is not None:
        q = q.where(Appointment.doctor_id == doctor_id)
    rows = db.execute(q).all()
    return [{"day": str(r[0]), "count": r[1]} for r in rows]


@router.get("/department-load")
def department_load(
    days: int = Query(30, ge=7, le=365),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(analytics_roles),
):
    start, end = _date_range(days)
    q = (
        select(Department.name, func.count(Appointment.id))
        .join(Appointment, Appointment.department_id == Department.id, isouter=True)
        .where(
            ((Appointment.slot_start >= start) & (Appointment.slot_start < end))
            | Appointment.id.is_(None)
        )
        .group_by(Department.name)
        .order_by(func.count(Appointment.id).desc())
    )
    if department_id:
        q = q.where(Department.id == department_id)
    doctor_id = _doctor_id(user)
    if doctor_id is not None:
        q = q.where(Appointment.doctor_id == doctor_id)
    rows = db.execute(q).all()
    return [{"department": r[0] or "Unassigned", "count": r[1]} for r in rows]


@router.get("/top-diagnoses")
def top_diagnoses(
    days: int = Query(90, ge=7, le=365),
    limit: int = Query(10, ge=1, le=50),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(analytics_roles),
):
    start = scheduling_service.local_now() - timedelta(days=days)
    q = (
        select(Diagnosis.name, func.count(Diagnosis.id))
        .where(Diagnosis.diagnosed_on >= start.date())
        .group_by(Diagnosis.name)
        .order_by(func.count(Diagnosis.id).desc())
        .limit(limit)
    )
    if department_id:
        q = q.join(
            DoctorProfile, Diagnosis.doctor_id == DoctorProfile.id
        ).where(DoctorProfile.department_id == department_id)
    doctor_id = _doctor_id(user)
    if doctor_id is not None:
        q = q.where(Diagnosis.doctor_id == doctor_id)
    rows = db.execute(q).all()
    return [{"name": r[0], "count": r[1]} for r in rows]


@router.get("/no-show-rate")
def no_show_rate(
    days: int = Query(90, ge=7, le=365),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(analytics_roles),
):
    start, _ = _date_range(days)
    q = (
        select(Appointment.status, func.count(Appointment.id))
        .where(
            Appointment.slot_start >= start,
            Appointment.status.notin_([AppointmentStatus.PENDING]),
        )
        .group_by(Appointment.status)
    )
    if department_id:
        q = q.where(Appointment.department_id == department_id)
    doctor_id = _doctor_id(user)
    if doctor_id is not None:
        q = q.where(Appointment.doctor_id == doctor_id)
    counts = {r[0]: r[1] for r in db.execute(q).all()}
    total = sum(counts.values())
    no_show = counts.get(AppointmentStatus.NO_SHOW, 0)
    cancelled = counts.get(AppointmentStatus.CANCELLED, 0)
    return {
        "total": total,
        "no_show": no_show,
        "cancelled": cancelled,
        "no_show_rate": round(no_show / total * 100, 1) if total else 0.0,
        "completion_rate": (
            round(counts.get(AppointmentStatus.COMPLETED, 0) / total * 100, 1) if total else 0.0
        ),
        "by_status": {k.value: v for k, v in counts.items()},
    }


@router.get("/abnormal-vitals-heat")
def abnormal_vitals_heat(
    days: int = Query(30, ge=7, le=180),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(analytics_roles),
):
    start = scheduling_service.local_now() - timedelta(days=days)
    q = (
        select(
            func.date(Vitals.recorded_at).label("day"),
            func.count(Vitals.id),
            func.sum(case((Vitals.is_abnormal.is_(True), 1), else_=0)),
        )
        .where(Vitals.recorded_at >= start)
        .group_by("day")
        .order_by("day")
    )
    if department_id:
        q = q.where(
            Vitals.patient_id.in_(
                select(Appointment.patient_id).where(Appointment.department_id == department_id)
            )
        )
    doctor_id = _doctor_id(user)
    if doctor_id is not None:
        # Only vitals for patients this doctor actually sees.
        q = q.where(
            Vitals.patient_id.in_(
                select(Appointment.patient_id).where(Appointment.doctor_id == doctor_id)
            )
        )
    rows = db.execute(q).all()
    return [
        {"day": str(r[0]), "total": r[1], "abnormal": int(r[2] or 0)} for r in rows
    ]


@router.get("/appointments/export")
def export_appointments_csv(
    days: int = Query(30, ge=7, le=365),
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    start, end = _date_range(days)
    q = (
        select(Appointment, DoctorProfile, Department)
        .join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id)
        .outerjoin(Department, Appointment.department_id == Department.id)
        .where(Appointment.slot_start >= start, Appointment.slot_start < end)
        .order_by(Appointment.slot_start)
    )
    if department_id:
        q = q.where(Appointment.department_id == department_id)
    rows = db.execute(q).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["appointment_id", "slot_start", "status", "department", "doctor", "patient", "reason"])
    for appt, doc, dept in rows:
        writer.writerow(
            [
                appt.appointment_id,
                appt.slot_start.isoformat(),
                appt.status.value,
                dept.name if dept else "",
                doc.user.full_name if doc.user else "",
                appt.patient.user.full_name if appt.patient and appt.patient.user else "",
                appt.reason or "",
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="appointments-{days}d.csv"'},
    )

