"""Authentication business logic: login, lockout, refresh, OTP password reset."""
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.audit import log_audit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_otp,
    hash_otp,
    hash_password,
    hash_token,
    password_policy_ok,
    verify_password,
    verify_otp_hash,
)
from app.db.models.users import OtpCode, RefreshToken, User


class AuthError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _find_user(db: Session, identifier: str) -> User | None:
    """Resolve an identifier case-insensitively for username/email.

    Admin-created accounts are normalised on write, but older rows may still
    contain mixed-case values; login must remain usable for those accounts.
    """
    ident = identifier.strip().lower()
    return db.execute(
        select(User).where(
            (func.lower(User.username) == ident)
            | (func.lower(User.email) == ident)
            | (User.mobile == identifier.strip())
        )
    ).scalar_one_or_none()


def login(db: Session, identifier: str, password: str) -> dict:
    user = _find_user(db, identifier)
    now = datetime.utcnow()

    # Same failure message regardless of reason (no account enumeration).
    generic = AuthError("INVALID_CREDENTIALS", "Incorrect username or password.", 401)

    if user is None:
        raise generic
    if user.locked_until and user.locked_until > now:
        raise AuthError("ACCOUNT_LOCKED", "Too many failed attempts. Try again later.", 423)
    if not user.is_active:
        raise AuthError("ACCOUNT_DISABLED", "This account is deactivated.", 403)
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.login_max_attempts:
            user.locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
            user.failed_login_attempts = 0
        db.commit()
        log_audit(
            db,
            action="LOGIN_FAILED",
            user_id=user.id,
            user_role=user.role.value,
            outcome="FAILURE",
            detail=f"failed attempt for {identifier}",
        )
        raise generic

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    access = create_access_token(user.id, user.role.value)
    refresh_raw, refresh_exp = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_raw),
            expires_at=refresh_exp,
        )
    )
    db.commit()
    log_audit(db, action="LOGIN_SUCCESS", user_id=user.id, user_role=user.role.value, outcome="SUCCESS")
    return {
        "access_token": access,
        "refresh_token": refresh_raw,
        "token_type": "bearer",
        "role": user.role.value,
        "full_name": user.full_name,
        "public_id": user.public_id,
    }


def refresh(db: Session, refresh_token: str) -> dict:
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("wrong type")
        user_id = int(payload["sub"])
    except Exception:
        raise AuthError("INVALID_TOKEN", "Session expired. Please sign in again.", 401)

    stored = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token))
    ).scalar_one_or_none()
    if stored is None or stored.revoked or stored.expires_at < datetime.utcnow():
        raise AuthError("INVALID_TOKEN", "Session expired. Please sign in again.", 401)

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("ACCOUNT_DISABLED", "This account is deactivated.", 403)

    stored.revoked = True
    access = create_access_token(user.id, user.role.value)
    refresh_raw, refresh_exp = create_refresh_token(user.id)
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(refresh_raw), expires_at=refresh_exp))
    db.commit()
    return {
        "access_token": access,
        "refresh_token": refresh_raw,
        "token_type": "bearer",
        "role": user.role.value,
        "full_name": user.full_name,
        "public_id": user.public_id,
    }


def logout(db: Session, refresh_token: str, user: User) -> dict:
    """Revoke only a refresh token that belongs to the authenticated user."""
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh" or int(payload["sub"]) != user.id:
            raise ValueError("wrong owner")
    except Exception:
        raise AuthError("INVALID_TOKEN", "Not authorized to revoke this session.", 403)

    row = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token))
    ).scalar_one_or_none()
    if row is not None:
        if row.user_id != user.id:
            raise AuthError("INVALID_TOKEN", "Not authorized to revoke this session.", 403)
        row.revoked = True
        db.commit()
    return {"status": "ok"}


def request_reset(db: Session, identifier: str) -> dict:
    """Always returns success (no account enumeration)."""
    user = _find_user(db, identifier)
    if user is not None:
        code = generate_otp()
        db.add(
            OtpCode(
                user_id=user.id,
                code_hash=hash_otp(code),
                expires_at=datetime.utcnow() + timedelta(minutes=10),
            )
        )
        db.commit()
    # A local one-time code is returned only when explicitly enabled. It is
    # never logged or included in normal API responses.
    return {"status": "ok", "dev_code": None}


def verify_reset_code(db: Session, identifier: str, code: str) -> dict:
    user = _find_user(db, identifier)
    if user is None:
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    otp = (
        db.execute(
            select(OtpCode)
            .where(OtpCode.user_id == user.id, OtpCode.used.is_(False))
            .order_by(OtpCode.id.desc())
        )
        .scalars()
        .first()
    )
    if otp is None or otp.expires_at < datetime.utcnow():
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    if otp.attempts >= 5:
        raise AuthError("TOO_MANY_ATTEMPTS", "Too many attempts. Request a new code.", 429)
    otp.attempts += 1
    if not verify_otp_hash(code, otp.code_hash):
        db.commit()
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    db.commit()
    return {"status": "ok"}


def reset_password(db: Session, identifier: str, code: str, new_password: str) -> dict:
    ok, msg = password_policy_ok(new_password)
    if not ok:
        raise AuthError("WEAK_PASSWORD", msg, 400)
    user = _find_user(db, identifier)
    if user is None:
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    otp = (
        db.execute(
            select(OtpCode)
            .where(OtpCode.user_id == user.id, OtpCode.used.is_(False))
            .order_by(OtpCode.id.desc())
        )
        .scalars()
        .first()
    )
    if otp is None or otp.expires_at < datetime.utcnow() or otp.used or otp.attempts >= 5:
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    if not verify_otp_hash(code, otp.code_hash):
        otp.attempts += 1
        db.commit()
        raise AuthError("INVALID_CODE", "Invalid or expired code.", 400)
    otp.used = True
    user.password_hash = hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    # Kill all sessions after reset.
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
    db.commit()
    log_audit(db, action="PASSWORD_RESET", user_id=user.id, user_role=user.role.value, outcome="SUCCESS")
    return {"status": "ok"}

