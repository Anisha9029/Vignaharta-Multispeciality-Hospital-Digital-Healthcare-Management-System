"""Auth endpoints: login, refresh, logout, OTP password reset, patient self-register."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import get_current_user
from app.core.ids import new_id
from app.core.security import hash_password, password_policy_ok
from app.db.models.users import PatientProfile, Role, User
from app.db.session import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    OtpVerifyRequest,
    PatientRegisterRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from app.services import auth_service
from app.services.auth_service import AuthError

router = APIRouter(prefix="/auth", tags=["auth"])


def _handle_auth_error(exc: AuthError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        return auth_service.login(db, body.identifier, body.password)
    except AuthError as e:
        raise _handle_auth_error(e)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.refresh(db, body.refresh_token)
    except AuthError as e:
        raise _handle_auth_error(e)


@router.post("/logout")
def logout(body: RefreshRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        result = auth_service.logout(db, body.refresh_token, user)
    except AuthError as e:
        raise _handle_auth_error(e)
    log_audit(db, action="LOGOUT", user_id=user.id, user_role=user.role.value, request=request)
    return result


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    return auth_service.request_reset(db, body.identifier)


@router.post("/verify-otp")
def verify_otp(body: OtpVerifyRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.verify_reset_code(db, body.identifier, body.code)
    except AuthError as e:
        raise _handle_auth_error(e)


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        return auth_service.reset_password(db, body.identifier, body.code, body.new_password)
    except AuthError as e:
        raise _handle_auth_error(e)


@router.post("/register/patient", status_code=201)
def register_patient(body: PatientRegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not body.consent:
        raise HTTPException(
            status_code=400,
            detail={"code": "CONSENT_REQUIRED", "message": "Please accept the privacy consent."},
        )
    ok, msg = password_policy_ok(body.password)
    if not ok:
        raise HTTPException(status_code=400, detail={"code": "WEAK_PASSWORD", "message": msg})
    username = body.username.strip().lower()
    email = body.email.lower() if body.email else None
    if db.query(User).filter(func.lower(User.username) == username).first():
        raise HTTPException(
            status_code=409,
            detail={"code": "USERNAME_TAKEN", "message": "That username is taken."},
        )
    user = User(
        public_id=new_id(db, "user"),
        username=username,
        email=email,
        mobile=body.mobile,
        password_hash=hash_password(body.password),
        full_name=body.full_name,
        role=Role.PATIENT,
    )
    db.add(user)
    db.flush()
    profile = PatientProfile(
        user_id=user.id,
        patient_id=new_id(db, "patient"),
        date_of_birth=body.date_of_birth,
        gender=body.gender,
        address=body.address,
        blood_group=body.blood_group,
        emergency_contact=body.emergency_contact,
    )
    db.add(profile)
    db.commit()
    log_audit(
        db,
        action="PATIENT_REGISTERED",
        user_id=user.id,
        user_role=user.role.value,
        entity="patient",
        entity_id=profile.patient_id,
        request=request,
    )
    return {"status": "ok", "patient_id": profile.patient_id, "username": user.username}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
