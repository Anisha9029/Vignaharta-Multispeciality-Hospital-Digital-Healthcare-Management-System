"""RBAC policy: object-level patient access checks."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.clinical import Appointment, AppointmentStatus, PatientAssignment
from app.db.models.users import PatientProfile, Role, User


def can_access_patient(db: Session, user: User, patient_id: int) -> bool:
    """Object-level policy. Admin: all. Patient: self only.
    Doctor: appointment or assignment relationship. Nurse: assigned only."""
    if user.role == Role.ADMIN:
        return True

    if user.role == Role.PATIENT:
        own = db.execute(
            select(PatientProfile.id).where(
                PatientProfile.user_id == user.id, PatientProfile.id == patient_id
            )
        ).first()
        return own is not None

    if user.role == Role.DOCTOR:
        if user.doctor is None:
            return False
        has_appt = db.execute(
            select(Appointment.id).where(
                Appointment.patient_id == patient_id,
                Appointment.doctor_id == user.doctor.id,
                Appointment.status.notin_(
                    [AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW, AppointmentStatus.RESCHEDULED]
                ),
            ).limit(1)
        ).first()
        assigned = db.execute(
            select(PatientAssignment.id).where(
                PatientAssignment.patient_id == patient_id,
                PatientAssignment.role == "DOCTOR",
                PatientAssignment.doctor_id == user.doctor.id,
                PatientAssignment.status != "Cancelled",
            ).limit(1)
        ).first()
        return has_appt is not None or assigned is not None

    if user.role == Role.NURSE:
        if user.nurse is None:
            return False
        assigned = db.execute(
            select(PatientAssignment.id).where(
                PatientAssignment.patient_id == patient_id,
                PatientAssignment.nurse_id == user.nurse.id,
                PatientAssignment.status != "Cancelled",
            ).limit(1)
        ).first()
        return assigned is not None

    # Pharmacists: no direct patient record access (prescriptions only).
    return False


def assert_can_access_patient(db: Session, user: User, patient_id: int) -> None:
    if not can_access_patient(db, user, patient_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Record not found."},
        )
