"""Admin user-management service: create + hard-delete users.

Only ADMIN may call these (enforced by `require_roles(Role.ADMIN)` on the router).
Hard delete removes the user row and its role profile; users with linked
clinical/business history are blocked with 409 so appointments, prescriptions,
inventory and audit history stay intact (disable instead).
"""
from fastapi import HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.ids import new_id
from app.core.security import hash_password, password_policy_ok
from app.db.models.clinical import (
    Appointment,
    CareInstruction,
    DoctorSchedule,
    MedicalRecord,
    NursingNote,
    PatientAssignment,
    Prescription,
    Vitals,
)
from app.db.models.pharmacy import DispensingRecord, InventoryTransaction
from app.services import scheduling_service
from app.db.models.system import AuditLog, ChatSession, DashboardConfig, Notification
from app.db.models.users import (
    AdminProfile,
    DoctorProfile,
    NurseProfile,
    OtpCode,
    PatientProfile,
    PharmacistProfile,
    RefreshToken,
    Role,
    User,
)
from app.schemas.auth import AdminCreateUserRequest


def normalise_identity(field: str, value: str | None) -> str | None:
    """Usernames/emails are stored lowercase; phone numbers keep formatting."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    return cleaned.lower() if field in ("username", "email") else cleaned


def _unique_or_409(db: Session, field: str, value: str | None, exclude_user_id: int | None = None) -> None:
    if not value:
        return
    column = {"username": User.username, "email": User.email, "mobile": User.mobile}[field]
    query = select(User.id).where(column == value)
    if exclude_user_id is not None:
        query = query.where(User.id != exclude_user_id)
    exists = db.execute(query.limit(1)).first()
    if exists:
        label = {"username": "Username", "email": "Email", "mobile": "Mobile number"}[field]
        raise HTTPException(
            status_code=409,
            detail={"code": "EXISTS", "message": f"{label} is already in use."},
        )


def ensure_not_last_admin(db: Session, target: User, action: str) -> None:
    """Protect the final active administrator from deletion/deactivation."""
    if target.role != Role.ADMIN or not target.is_active:
        return
    active_admins = db.execute(
        select(func.count(User.id)).where(User.role == Role.ADMIN, User.is_active.is_(True))
    ).scalar() or 0
    if active_admins <= 1:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "LAST_ADMIN",
                "message": f"Cannot {action} the last active administrator. Activate or create another administrator first.",
            },
        )


def create_user(db: Session, payload: AdminCreateUserRequest, request: Request | None, actor: User) -> User:
    role = Role(payload.role)
    ok, msg = password_policy_ok(payload.password)
    if not ok:
        raise HTTPException(status_code=422, detail={"code": "WEAK_PASSWORD", "message": msg})
    username = normalise_identity("username", payload.username)
    email = normalise_identity("email", payload.email)
    mobile = normalise_identity("mobile", payload.mobile)
    if not username:
        raise HTTPException(status_code=422, detail={"code": "INVALID_USERNAME", "message": "Username is required."})
    _unique_or_409(db, "username", username)
    _unique_or_409(db, "email", email)
    _unique_or_409(db, "mobile", mobile)

    kind = {"PATIENT": "patient", "DOCTOR": "doctor", "NURSE": "nurse", "PHARMACIST": "pharmacist", "ADMIN": "admin"}[role.value]
    user = User(
        public_id=new_id(db, kind),
        username=username,
        email=email,
        mobile=mobile,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=role,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail={"code": "EXISTS", "message": "Username, email or mobile is already in use."})

    if role == Role.PATIENT:
        db.add(PatientProfile(user_id=user.id, patient_id=new_id(db, "patient")))
    elif role == Role.DOCTOR:
        profile = DoctorProfile(
            user_id=user.id,
            doctor_id=new_id(db, "doctor"),
            department_id=payload.department_id,
            specialization=payload.specialization,
            is_available=True,
        )
        db.add(profile)
        db.flush()
        # The booking directory only lists doctors with a schedule valid on the
        # selected day. Without this, a newly added doctor is invisible to
        # patients even though the account exists. Use the configured MORNING
        # shift bounds so the doctor is immediately bookable on weekdays;
        # administrators can adjust or remove these rows in Doctor Scheduling.
        start, end = scheduling_service.shift_bounds(db, "MORNING")
        today = scheduling_service.local_today()
        for weekday in range(5):
            db.add(
                DoctorSchedule(
                    doctor_id=profile.id,
                    weekday=weekday,
                    shift="MORNING",
                    start_time=start,
                    end_time=end,
                    slot_minutes=20,
                    max_per_slot=2,
                    is_active=True,
                    valid_from=today,
                    valid_until=None,
                )
            )
    elif role == Role.NURSE:
        db.add(NurseProfile(user_id=user.id, nurse_id=new_id(db, "nurse"), ward=payload.ward, shift=payload.shift))
    elif role == Role.PHARMACIST:
        db.add(PharmacistProfile(user_id=user.id, pharmacist_id=new_id(db, "pharmacist")))
    else:
        db.add(AdminProfile(user_id=user.id, admin_id=new_id(db, "admin")))
    db.commit()
    db.refresh(user)
    log_audit(
        db, action="USER_CREATED", user_id=actor.id, user_role="ADMIN",
        entity="USER", entity_id=user.public_id, request=request,
        detail=f"{role.value}:{user.username}"[:200],
    )
    return user


def user_to_dict(u: User) -> dict:
    return {
        "id": u.id,
        "public_id": u.public_id,
        "full_name": u.full_name,
        "username": u.username,
        "email": u.email,
        "mobile": u.mobile,
        "role": u.role.value,
        "is_active": u.is_active,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }


def edit_user(
    db: Session,
    target: User,
    changes: dict[str, str | None],
    request: Request | None,
    actor: User,
) -> User:
    """Update profile fields with case-insensitive uniqueness validation."""
    updates: dict[str, str | None] = {}
    for field in ("full_name", "username", "email", "mobile"):
        if field not in changes or changes[field] is None:
            continue
        value = normalise_identity(field, changes[field])
        if field in ("username", "email", "mobile"):
            _unique_or_409(db, field, value, exclude_user_id=target.id)
        setattr(target, field, value)
        updates[field] = value
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={"code": "EXISTS", "message": "Username, email or mobile is already in use."},
        )
    db.refresh(target)
    log_audit(
        db,
        action="USER_EDIT",
        user_id=actor.id,
        user_role="ADMIN",
        entity="USER",
        entity_id=target.public_id,
        detail=f"{target.role.value}:{target.username}"[:200],
        request=request,
    )
    return target


def reset_password(
    db: Session,
    target: User,
    new_password: str,
    request: Request | None,
    actor: User,
) -> dict:
    """Admin-initiated password reset that also revokes active sessions."""
    ok, msg = password_policy_ok(new_password)
    if not ok:
        raise HTTPException(status_code=400, detail={"code": "WEAK_PASSWORD", "message": msg})
    target.password_hash = hash_password(new_password)
    target.failed_login_attempts = 0
    target.locked_until = None
    db.query(RefreshToken).filter(RefreshToken.user_id == target.id).update({"revoked": True})
    db.commit()
    log_audit(
        db,
        action="ADMIN_PASSWORD_RESET",
        user_id=actor.id,
        user_role="ADMIN",
        entity="user",
        entity_id=target.id,
        request=request,
    )
    return {"status": "ok"}


def toggle_active(
    db: Session,
    target: User,
    request: Request | None,
    actor: User,
) -> dict:
    """Toggle a user account, protecting the final active administrator."""
    if target.id == actor.id:
        raise HTTPException(status_code=409, detail={"code": "SELF", "message": "You cannot deactivate yourself."})
    if target.is_active:
        ensure_not_last_admin(db, target, "deactivate")
    target.is_active = not target.is_active
    if not target.is_active:
        db.query(RefreshToken).filter(RefreshToken.user_id == target.id).update({"revoked": True})
    db.commit()
    log_audit(
        db,
        action="USER_TOGGLED",
        user_id=actor.id,
        user_role="ADMIN",
        entity="user",
        entity_id=target.id,
        detail=f"active={target.is_active}",
        request=request,
    )
    return {"id": target.id, "is_active": target.is_active}


def _profile_pk(db: Session, user: User) -> int | None:
    """Role-profile PK (patients/doctors/...) for history checks."""
    model = {
        Role.PATIENT: PatientProfile, Role.DOCTOR: DoctorProfile,
        Role.NURSE: NurseProfile, Role.PHARMACIST: PharmacistProfile,
    }.get(user.role)
    if model is None:
        return None
    return db.execute(select(model.id).where(model.user_id == user.id)).scalar_one_or_none()


def delete_user(db: Session, user_id: int, request: Request | None, actor: User) -> dict:
    """Hard-delete a user with no linked history. Blocked (409) otherwise."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "User not found."})
    if target.id == actor.id:
        raise HTTPException(status_code=409, detail={"code": "SELF", "message": "You cannot delete your own account."})

    ensure_not_last_admin(db, target, "delete")

    pk = _profile_pk(db, target)

    def has(q) -> bool:
        return db.execute(q.limit(1)).first() is not None

    linked = False
    if target.role == Role.PATIENT and pk is not None:
        linked = any(
            has(select(m.id).where(m.patient_id == pk))
            for m in (Appointment, MedicalRecord, Prescription, Vitals, NursingNote, CareInstruction, PatientAssignment)
        )
    elif target.role == Role.DOCTOR and pk is not None:
        linked = any(
            has(select(m.id).where(getattr(m, col) == pk))
            for m, col in (
                (Appointment, "doctor_id"), (Prescription, "doctor_id"),
                (CareInstruction, "doctor_id"), (PatientAssignment, "doctor_id"),
            )
        )
    elif target.role == Role.NURSE and pk is not None:
        linked = has(select(NursingNote.id).where(NursingNote.nurse_id == pk)) or has(
            select(PatientAssignment.id).where(PatientAssignment.nurse_id == pk)
        )
    elif target.role == Role.PHARMACIST:
        linked = has(select(DispensingRecord.id).where(DispensingRecord.dispensed_by == target.id)) or has(
            select(InventoryTransaction.id).where(InventoryTransaction.performed_by == target.id)
        )
    if not linked:
        linked = (
            has(select(AuditLog.id).where(AuditLog.user_id == target.id))
            or has(select(Notification.id).where(Notification.user_id == target.id))
            or has(select(DashboardConfig.id).where(DashboardConfig.user_id == target.id))
            or has(select(ChatSession.id).where(ChatSession.user_id == target.id))
        )
    if linked:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "HAS_HISTORY",
                "message": "This user has hospital records and cannot be permanently deleted. Disable the account instead.",
            },
        )

    username, public_id, role_value = target.username, target.public_id, target.role.value
    db.execute(RefreshToken.__table__.delete().where(RefreshToken.user_id == target.id))
    db.execute(OtpCode.__table__.delete().where(OtpCode.user_id == target.id))
    for model in (PatientProfile, DoctorProfile, NurseProfile, PharmacistProfile, AdminProfile):
        db.execute(model.__table__.delete().where(model.user_id == target.id))
    db.delete(target)
    db.commit()
    log_audit(
        db, action="USER_DELETED", user_id=actor.id, user_role="ADMIN",
        entity="USER", entity_id=public_id, request=request,
        detail=f"{role_value}:{username}"[:200],
    )
    return {"status": "deleted", "public_id": public_id}

