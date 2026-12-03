"""Admin: user management, departments, settings, audit viewer, dashboard KPIs."""
import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import require_roles
from app.core.vital_thresholds import SETTING_KEY as VITAL_SETTING_KEY
from app.core.vital_thresholds import load_thresholds
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Consultation,
    Department,
    Diagnosis,
    DoctorSchedule,
    MedicalRecord,
    PatientAssignment,
    Vitals,
)
from app.db.models.system import AuditLog, SystemSetting
from app.db.models.users import DoctorProfile, NurseProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.schemas.auth import AdminCreateUserRequest, AdminEditUserRequest, AdminResetPasswordRequest
from app.schemas.domain import (
    NurseAssignmentCreate,
    NurseAssignmentUpdate,
    NurseAssignmentOut,
)
from app.services import admin_service, nurse_service, scheduling_service

router = APIRouter(prefix="/admin", tags=["admin"])

admin_only = require_roles(Role.ADMIN)


@router.get("/kpi")
def dashboard_kpis(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    today = scheduling_service.local_today()
    month_start = today.replace(day=1)
    tomorrow = today + timedelta(days=1)

    total_patients = db.execute(
        select(func.count(User.id)).where(User.role == Role.PATIENT, User.is_active.is_(True))
    ).scalar() or 0
    todays_appts = db.execute(
        select(func.count(Appointment.id)).where(
            Appointment.slot_start >= datetime.combine(today, datetime.min.time()),
            Appointment.slot_start < datetime.combine(tomorrow, datetime.min.time()),
            Appointment.status.notin_([AppointmentStatus.CANCELLED]),
        )
    ).scalar() or 0
    month_appts = db.execute(
        select(func.count(Appointment.id)).where(
            Appointment.slot_start >= datetime.combine(month_start, datetime.min.time()),
            Appointment.status.notin_([AppointmentStatus.CANCELLED]),
        )
    ).scalar() or 0
    pending = db.execute(
        select(func.count(Appointment.id)).where(Appointment.status == AppointmentStatus.PENDING)
    ).scalar() or 0
    return {
        "total_patients": total_patients,
        "todays_appointments": todays_appts,
        "month_appointments": month_appts,
        "pending_appointments": pending,
    }


@router.get("/users")
def list_users(
    role: str | None = None,
    search: str | None = None,
    demo_only: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    q = select(User)
    if demo_only:
        q = q.where(User.is_demo.is_(True))
    if role:
        q = q.where(User.role == Role(role))
    if search:
        like = f"%{search}%"
        q = q.where((User.full_name.like(like)) | (User.username.like(like)))
    rows = db.execute(q.order_by(User.id.desc()).limit(200)).scalars().all()
    return [
        {
            "id": u.id,
            "public_id": u.public_id,
            "full_name": u.full_name,
            "username": u.username,
            "email": u.email,
            "mobile": u.mobile,
            "role": u.role.value,
            "is_active": u.is_active,
            "is_demo": u.is_demo,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in rows
    ]


@router.get("/nurses")
def list_nurses(
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """List active nurse profiles only — this is the canonical dropdown source."""
    rows = db.execute(
        select(NurseProfile, User)
        .join(User, NurseProfile.user_id == User.id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    return [
        {
            "id": np.id,
            "nurse_id": np.nurse_id,
            "full_name": u.full_name,
            "username": u.username,
            "ward": np.ward,
            "shift": np.shift,
            "is_active": True,
        }
        for np, u in rows
    ]


@router.post("/users")
def create_user(
    body: AdminCreateUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """Admin creates any role account (used by the Users page Add-user modal)."""
    created = admin_service.create_user(db, body, request, user)
    return admin_service.user_to_dict(created)


@router.put("/users/{user_id}")
def edit_user(
    user_id: int,
    body: AdminEditUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """Admin edits another user's profile details (full_name, username, email, mobile)."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found."})
    changes = {field: getattr(body, field, None) for field in ("full_name", "username", "email", "mobile")}
    edited = admin_service.edit_user(db, target, changes, request, user)
    return admin_service.user_to_dict(edited)


@router.post("/users/{user_id}/toggle-active")
def toggle_active(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found."})
    return admin_service.toggle_active(db, target, request, user)


@router.post("/users/{user_id}/reset-password")
def admin_reset_password(
    user_id: int,
    body: AdminResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found."})
    return admin_service.reset_password(db, target, body.new_password, request, user)


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """Admin permanently removes a user with no linked history (409 otherwise)."""
    return admin_service.delete_user(db, user_id, request, user)


@router.get("/departments")
def list_departments(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    q = select(Department)
    if not include_inactive:
        q = q.where(Department.is_active.is_(True))
    rows = db.execute(q.order_by(Department.name)).scalars().all()
    return [_department_payload(db, d) for d in rows]


def _department_head(db: Session, department: Department) -> dict | None:
    if department.head_doctor_id is None:
        return None
    row = db.execute(
        select(DoctorProfile, User)
        .join(User, DoctorProfile.user_id == User.id)
        .where(DoctorProfile.id == department.head_doctor_id)
    ).one_or_none()
    if row is None:
        return None
    doctor, user = row
    return {"id": doctor.id, "full_name": user.full_name}


def _department_payload(db: Session, d: Department) -> dict:
    doctor_count = db.execute(
        select(func.count(DoctorProfile.id))
        .join(User, DoctorProfile.user_id == User.id)
        .where(DoctorProfile.department_id == d.id, User.is_active.is_(True))
    ).scalar()
    return {
        "id": d.id,
        "name": d.name,
        "description": d.description,
        "is_active": d.is_active,
        "doctor_count": doctor_count or 0,
        "head_doctor_id": d.head_doctor_id,
        "head_doctor": _department_head(db, d),
    }


def _validate_head_doctor(db: Session, value) -> int | None:
    if value in (None, ""):
        return None
    try:
        doctor_id = int(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail={"code": "INVALID_HEAD", "message": "Invalid head doctor."})
    row = db.execute(
        select(DoctorProfile.id)
        .join(User, DoctorProfile.user_id == User.id)
        .where(DoctorProfile.id == doctor_id, User.is_active.is_(True))
    ).first()
    if row is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_HEAD", "message": "Head doctor must be an active doctor."})
    return doctor_id


def _validate_department_name(db: Session, name: str, exclude_id: int | None = None) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail={"code": "EMPTY", "message": "Name required."})
    q = select(Department.id).where(func.lower(Department.name) == cleaned.lower())
    if exclude_id is not None:
        q = q.where(Department.id != exclude_id)
    if db.execute(q).first() is not None:
        raise HTTPException(status_code=409, detail={"code": "EXISTS", "message": "Department exists."})
    return cleaned


@router.post("/departments", status_code=201)
def create_department(
    body: dict,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    name = _validate_department_name(db, str(body.get("name") or ""))
    d = Department(
        name=name,
        description=(body.get("description") or None),
        is_active=bool(body.get("is_active", True)),
        head_doctor_id=_validate_head_doctor(db, body.get("head_doctor_id")),
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    log_audit(db, action="DEPARTMENT_CREATED", user_id=user.id, user_role=user.role.value,
              entity="department", entity_id=str(d.id), detail=name, request=request)
    return _department_payload(db, d)


@router.put("/departments/{department_id}")
def update_department(
    department_id: int,
    body: dict,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    d = db.get(Department, department_id)
    if d is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Department not found."})
    if "name" in body:
        d.name = _validate_department_name(db, str(body.get("name") or ""), exclude_id=d.id)
    if "description" in body:
        d.description = body.get("description") or None
    if "is_active" in body:
        d.is_active = bool(body.get("is_active"))
    if "head_doctor_id" in body:
        d.head_doctor_id = _validate_head_doctor(db, body.get("head_doctor_id"))
    db.commit()
    db.refresh(d)
    log_audit(db, action="DEPARTMENT_UPDATED", user_id=user.id, user_role=user.role.value,
              entity="department", entity_id=str(d.id), detail=d.name, request=request)
    return _department_payload(db, d)


@router.delete("/departments/{department_id}", status_code=204)
def delete_department(
    department_id: int,
    reassign_to: int | None = None,
    request: Request = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """Safely delete a department after doctors/appointments are reassigned."""
    d = db.get(Department, department_id)
    if d is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Department not found."})
    doctors = db.execute(
        select(func.count(DoctorProfile.id))
        .join(User, DoctorProfile.user_id == User.id)
        .where(DoctorProfile.department_id == d.id, User.is_active.is_(True))
    ).scalar() or 0
    appointments = db.execute(
        select(func.count(Appointment.id)).where(Appointment.department_id == d.id)
    ).scalar() or 0
    if doctors or appointments:
        if reassign_to is None:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "DEPARTMENT_IN_USE",
                    "message": f"Department has {doctors} active doctor(s) and {appointments} appointment(s). Reassign them before deletion.",
                },
            )
        target = db.get(Department, reassign_to)
        if target is None or target.id == d.id or not target.is_active:
            raise HTTPException(
                status_code=422,
                detail={"code": "INVALID_REASSIGNMENT", "message": "Choose a different active department."},
            )
        db.query(DoctorProfile).filter(DoctorProfile.department_id == d.id).update(
            {"department_id": target.id}, synchronize_session=False
        )
        db.query(Appointment).filter(Appointment.department_id == d.id).update(
            {"department_id": target.id}, synchronize_session=False
        )
    db.delete(d)
    db.commit()
    log_audit(db, action="DEPARTMENT_DELETED", user_id=user.id, user_role=user.role.value,
              entity="department", entity_id=str(d.id),
              detail=f"{d.name} (reassigned_to={reassign_to})", request=request)
    return None


@router.get("/doctors")
def list_doctors(
    department_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    """Active doctors only — every scheduling dropdown uses this canonical list."""
    q = (
        select(DoctorProfile, User, Department)
        .join(User, DoctorProfile.user_id == User.id)
        .outerjoin(Department, DoctorProfile.department_id == Department.id)
        .where(User.is_active.is_(True))
    )
    if department_id is not None:
        q = q.where(DoctorProfile.department_id == department_id)
    rows = db.execute(q.order_by(User.full_name)).all()
    return [
        {
            "id": doc.id,
            "user_id": u.id,
            "doctor_id": doc.doctor_id,
            "full_name": u.full_name,
            "username": u.username,
            "specialization": doc.specialization,
            "department_id": dept.id if dept else None,
            "department": dept.name if dept else None,
            "is_available": doc.is_available,
            "is_active": True,
            "schedules": [
                {
                    "weekday": s.weekday,
                    "start_time": s.start_time,
                    "end_time": s.end_time,
                    "slot_minutes": s.slot_minutes,
                }
                for s in db.execute(
                    select(DoctorSchedule).where(DoctorSchedule.doctor_id == doc.id, DoctorSchedule.is_active.is_(True))
                ).scalars().all()
            ],
        }
        for doc, u, dept in rows
    ]


@router.get("/settings")
def get_settings_api(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    rows = db.execute(select(SystemSetting)).scalars().all()
    return {s.key: {"value": s.value, "group": s.group} for s in rows}


@router.put("/settings")
def update_settings(body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    for key, value in (body.get("settings") or {}).items():
        row = db.execute(select(SystemSetting).where(SystemSetting.key == key)).scalar_one_or_none()
        if row is None:
            row = SystemSetting(key=key, value=str(value), group=body.get("group"))
            db.add(row)
        else:
            row.value = str(value)
    db.commit()
    log_audit(db, action="SETTINGS_UPDATED", user_id=user.id, user_role="ADMIN", request=request,
              detail=", ".join((body.get("settings") or {}).keys())[:200])
    return {"status": "ok"}


@router.get("/vital-thresholds")
def get_vital_thresholds(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """Effective, documented vital thresholds (defaults merged with overrides)."""
    return {"thresholds": load_thresholds(db), "source": VITAL_SETTING_KEY}


@router.put("/vital-thresholds")
def update_vital_thresholds(
    body: dict, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_only)
):
    """Persist threshold overrides. Unknown keys are ignored; values are validated."""
    from app.core.vital_thresholds import DEFAULT_THRESHOLDS

    incoming = body.get("thresholds")
    if not isinstance(incoming, dict):
        raise HTTPException(
            status_code=422, detail={"code": "INVALID", "message": "thresholds object required."}
        )
    cleaned: dict = {}
    for key, value in incoming.items():
        if key not in DEFAULT_THRESHOLDS or not isinstance(value, dict):
            continue
        entry: dict = {}
        for bound in ("min", "max"):
            if bound in value:
                bound_value = value[bound]
                if bound_value is not None and not isinstance(bound_value, (int, float)):
                    raise HTTPException(
                        status_code=422,
                        detail={"code": "INVALID", "message": f"{key}.{bound} must be numeric or null."},
                    )
                entry[bound] = bound_value
        cleaned[key] = entry
    row = db.execute(select(SystemSetting).where(SystemSetting.key == VITAL_SETTING_KEY)).scalar_one_or_none()
    if row is None:
        row = SystemSetting(key=VITAL_SETTING_KEY, value=json.dumps(cleaned), group="clinical")
        db.add(row)
    else:
        row.value = json.dumps(cleaned)
    db.commit()
    log_audit(
        db,
        action="VITAL_THRESHOLDS_UPDATED",
        user_id=user.id,
        user_role="ADMIN",
        request=request,
        detail=", ".join(cleaned.keys())[:200],
    )
    return {"thresholds": load_thresholds(db), "status": "ok"}


@router.get("/clinical-duplicates")
def clinical_duplicates(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """Safe report of suspected duplicate clinical rows.

    This endpoint is read-only. It never deletes or mutates data; destructive
    cleanup requires explicit user approval after reviewing this report.
    """
    diagnosis_dupes = db.execute(
        select(
            Diagnosis.patient_id,
            func.lower(Diagnosis.name).label("name"),
            Diagnosis.diagnosed_on,
            func.count(Diagnosis.id).label("count"),
        )
        .group_by(Diagnosis.patient_id, func.lower(Diagnosis.name), Diagnosis.diagnosed_on)
        .having(func.count(Diagnosis.id) > 1)
    ).all()
    record_dupes = db.execute(
        select(MedicalRecord.appointment_id, func.count(MedicalRecord.id).label("count"))
        .where(MedicalRecord.appointment_id.is_not(None))
        .group_by(MedicalRecord.appointment_id)
        .having(func.count(MedicalRecord.id) > 1)
    ).all()
    consultation_dupes = db.execute(
        select(Consultation.appointment_id, func.count(Consultation.id).label("count"))
        .group_by(Consultation.appointment_id)
        .having(func.count(Consultation.id) > 1)
    ).all()
    vitals_dupes = db.execute(
        select(
            Vitals.patient_id,
            Vitals.recorded_at,
            func.count(Vitals.id).label("count"),
        )
        .group_by(Vitals.patient_id, Vitals.recorded_at)
        .having(func.count(Vitals.id) > 1)
    ).all()
    total = (
        len(diagnosis_dupes)
        + len(record_dupes)
        + len(consultation_dupes)
        + len(vitals_dupes)
    )
    return {
        "read_only": True,
        "destructive_action_taken": False,
        "requires_user_approval_for_cleanup": True,
        "suspected_groups": total,
        "diagnoses": [
            {
                "patient_id": row.patient_id,
                "name": row.name,
                "diagnosed_on": row.diagnosed_on.isoformat() if row.diagnosed_on else None,
                "count": int(row.count),
            }
            for row in diagnosis_dupes
        ],
        "medical_records_per_appointment": [
            {"appointment_id": row.appointment_id, "count": int(row.count)}
            for row in record_dupes
        ],
        "consultations_per_appointment": [
            {"appointment_id": row.appointment_id, "count": int(row.count)}
            for row in consultation_dupes
        ],
        "vitals_same_timestamp": [
            {
                "patient_id": row.patient_id,
                "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
                "count": int(row.count),
            }
            for row in vitals_dupes
        ],
        "note": (
            "Suspected duplicates are reported for human review only. No rows were "
            "deleted. Obtain explicit approval before running any cleanup."
        ),
    }


@router.get("/audit-logs")
def audit_logs(
    page: int = 1,
    action: str | None = None,
    outcome: str | None = None,
    entity: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    q = select(AuditLog)
    if action:
        q = q.where(AuditLog.action.like(f"%{action}%"))
    if outcome:
        q = q.where(AuditLog.outcome == outcome)
    if entity:
        entities = [item.strip() for item in entity.split(",") if item.strip()]
        if entities:
            q = q.where(AuditLog.entity.in_(entities))
    total = db.execute(select(func.count()).select_from(q.subquery())).scalar() or 0
    rows = db.execute(
        q.order_by(AuditLog.id.desc()).offset((page - 1) * 50).limit(50)
    ).scalars().all()
    return {
        "total": total,
        "page": page,
        "logs": [
            {
                "id": a.id,
                "user_id": a.user_id,
                "user_role": a.user_role,
                "action": a.action,
                "entity": a.entity,
                "entity_id": a.entity_id,
                "ip_address": a.ip_address,
                "outcome": a.outcome,
                "detail": a.detail,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ],
    }



# ---------------------------------------------------------------------------
# Nurse scheduling (admin)
# ---------------------------------------------------------------------------


@router.get("/patients")
def list_patients(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    rows = db.execute(
        select(PatientProfile, User)
        .join(User, PatientProfile.user_id == User.id)
        .where(User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    out = []
    for pp, u in rows:
        out.append(
            {
                "id": pp.id,
                "patient_id": pp.patient_id,
                "full_name": u.full_name,
                "username": u.username,
                "gender": pp.gender,
                "blood_group": pp.blood_group,
                "user_id": u.id,
                "is_active": u.is_active,
            }
        )
    return out


@router.get("/appointments")
def admin_appointments(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    rows = (
        db.execute(
            select(Appointment, DoctorProfile, PatientProfile, User)
            .join(DoctorProfile, Appointment.doctor_id == DoctorProfile.id)
            .join(PatientProfile, Appointment.patient_id == PatientProfile.id)
            .join(User, PatientProfile.user_id == User.id)
            .order_by(Appointment.slot_start.desc())
        )
        .all()
    )
    return [
        {
            "id": a.id,
            "appointment_id": a.appointment_id,
            "patient_id": p.id,
            "patient_ref": p.patient_id,
            "patient_name": u.full_name,
            "doctor_id": d.id,
            "doctor_name": d.user.full_name if d.user else None,
            "slot_start": a.slot_start.isoformat(),
            "status": a.status.value,
            "reason": a.reason,
        }
        for a, d, p, u in rows
    ]


@router.get("/nurse-assignments", response_model=list[NurseAssignmentOut])
def admin_list_assignments(
    nurse_id: int | None = None,
    patient_id: int | None = None,
    date: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    assignment_date = None
    if date:
        from datetime import date as _date

        assignment_date = _date.fromisoformat(date)
    rows = nurse_service.list_assignments(
        db,
        nurse_id=nurse_id,
        patient_id=patient_id,
        assignment_date=assignment_date,
        status=status,
        actor=user,
        admin=True,
    )
    return [NurseAssignmentOut.model_validate(_assignment_out_dict(db, a)) for a in rows]


def _assignment_out_dict(db: Session, a: PatientAssignment) -> dict:
    return {
        "id": a.id,
        "patient_id": a.patient_id,
        "patient_ref": a.patient.patient_id if a.patient else None,
        "patient_name": a.patient.user.full_name if a.patient and a.patient.user else None,
        "nurse_id": a.nurse_id,
        "nurse_ref": a.nurse.nurse_id if a.nurse else None,
        "nurse_name": a.nurse.user.full_name if a.nurse and a.nurse.user else None,
        "doctor_id": a.doctor_id,
        "appointment_id": a.appointment_id,
        "appointment_ref": a.appointment.appointment_id if a.appointment else None,
        "assignment_date": a.assignment_date.isoformat() if a.assignment_date else None,
        "start_time": a.start_time,
        "end_time": a.end_time,
        "shift": a.shift,
        "status": a.status,
        "notes": a.notes,
        "condition_status": a.condition_status,
        "condition_remarks": a.condition_remarks,
        "assigned_at": a.assigned_at.isoformat(),
    }


@router.post("/nurse-assignments", response_model=NurseAssignmentOut, status_code=201)
def admin_create_assignment(
    body: NurseAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    row = nurse_service.create_assignment(db, body, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_CREATE",
        user_id=user.id,
        user_role="ADMIN",
        entity="patient_assignment",
        entity_id=str(row.id),
        detail=f"patient {row.patient_id} -> nurse {row.nurse_id}",
        request=request,
    )
    return NurseAssignmentOut.model_validate(_assignment_out_dict(db, row))


@router.put("/nurse-assignments/{assignment_id}", response_model=NurseAssignmentOut)
def admin_update_assignment(
    assignment_id: int,
    body: NurseAssignmentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    row = nurse_service.update_assignment(db, assignment_id, body, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_UPDATE",
        user_id=user.id,
        user_role="ADMIN",
        entity="patient_assignment",
        entity_id=str(row.id),
        detail="updated",
        request=request,
    )
    return NurseAssignmentOut.model_validate(_assignment_out_dict(db, row))


@router.delete("/nurse-assignments/{assignment_id}", status_code=204)
def admin_cancel_assignment(
    assignment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
):
    nurse_service.cancel_assignment(db, assignment_id, user)
    log_audit(
        db,
        action="NURSE_ASSIGNMENT_CANCEL",
        user_id=user.id,
        user_role="ADMIN",
        entity="patient_assignment",
        entity_id=str(assignment_id),
        detail="cancelled",
        request=request,
    )
    return None
