"""Nurse module: vitals entry with abnormal flags, notes, assigned patients."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_roles
from app.core.rbac import assert_can_access_patient
from app.db.models.clinical import (
    CareInstruction,
    NursingNote,
    PatientAssignment,
    Prescription,
    PrescriptionStatus,
    Vitals,
)
from app.db.models.users import PatientProfile, Role, User
from app.schemas.domain import NursingCareCompleteIn, NursingCareRecordIn, VitalsIn, VitalsOut
from app.services import nurse_service, notification_service

router = APIRouter(prefix="/nurse", tags=["nurse"])


@router.get("/assignments", response_model=list)
def list_assignments_nurse(
    user: User = Depends(require_roles(Role.NURSE)),
    db: Session = Depends(get_db),
):
    """List nurse's patient assignments with the fields the ward dashboard needs."""
    from app.routers.admin import _assignment_out_dict

    assignments = nurse_service.list_assignments(db, actor=user, admin=False)
    return [_assignment_out_dict(db, a) for a in assignments]


@router.post("/vitals", response_model=VitalsOut, status_code=201)
def record_vitals(
    body: VitalsIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Record vitals for an assigned patient."""
    assert_can_access_patient(db, user, body.patient_id)

    # Check for abnormal vitals and require confirmation
    abnormal_reasons = nurse_service.evaluate_abnormal(body, db)
    if abnormal_reasons:
        if not body.confirm_abnormal:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"error": {"code": "ABNORMAL_VITALS", "reasons": abnormal_reasons}},
            )
        # If confirmed, proceed without the abnormal check block

    vitals = nurse_service.record_vitals(body.patient_id, body, db, user)

    # The service persists the report first and then notifies the responsible
    # doctor; a notification failure never discards the saved readings.
    return VitalsOut.model_validate(vitals)


@router.get("/patients/{patient_id}/vitals", response_model=list[VitalsOut])
def get_patient_vitals(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Get vitals history for an assigned patient, newest reading first."""
    assert_can_access_patient(db, user, patient_id)
    rows = db.execute(
        select(Vitals)
        .where(Vitals.patient_id == patient_id)
        .order_by(Vitals.recorded_at.desc(), Vitals.id.desc())
    ).scalars().all()
    return [VitalsOut.model_validate(row) for row in rows]


@router.put("/vitals/{vitals_id}", response_model=VitalsOut)
def edit_vitals(
    vitals_id: int,
    body: VitalsIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Correct a reading; the original values and editor are preserved."""
    row = nurse_service.update_vitals(db, vitals_id, body, user)
    return VitalsOut.model_validate(row)


@router.get("/patients/{patient_id}/care-instructions")
def get_care_instructions(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Doctor-authored care instructions the nurse must follow for this patient."""
    assert_can_access_patient(db, user, patient_id)
    rows = db.execute(
        select(CareInstruction)
        .where(CareInstruction.patient_id == patient_id)
        .order_by(CareInstruction.created_at.desc())
    ).scalars().all()
    return [
        {
            "id": row.id,
            "instruction": row.instruction,
            "is_done": row.is_done,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]


@router.get("/patients/{patient_id}/care-records")
def list_care_records_for_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Nursing care records (PENDING/COMPLETED) for an assigned patient."""
    assert_can_access_patient(db, user, patient_id)
    rows = nurse_service.list_care_records(db, patient_id)
    return [care_record_payload(row) for row in rows]


@router.post("/care-records", status_code=201)
def create_care_record(
    body: NursingCareRecordIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Create a nursing care record for an assigned patient."""
    if user.nurse is None:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Nurse profile required."})
    row = nurse_service.create_care_record(
        db,
        patient_id=body.patient_id,
        nurse_id=user.nurse.id,
        care_details=body.care_details,
        notes=body.notes,
        encounter_id=body.encounter_id,
        status_value=body.status,
        actor=user,
    )
    return care_record_payload(row)


@router.post("/care-records/{record_id}/complete")
def complete_care_record(
    record_id: int,
    body: NursingCareCompleteIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Mark an authored care record COMPLETED (idempotent-safe: 409 if repeated)."""
    row = nurse_service.complete_care_record(db, record_id, body.notes, user)
    return care_record_payload(row)


def care_record_payload(row) -> dict:
    return {
        "id": row.id,
        "patient_id": row.patient_id,
        "nurse_id": row.nurse_id,
        "nurse_name": row.nurse.user.full_name if row.nurse and row.nurse.user else None,
        "doctor_id": row.doctor_id,
        "assignment_id": row.assignment_id,
        "encounter_id": row.encounter_id,
        "care_details": row.care_details,
        "notes": row.notes,
        "status": row.status,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.get("/patients/{patient_id}/notes")
def list_notes(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Read the nursing note history for an assigned patient, newest first."""
    assert_can_access_patient(db, user, patient_id)
    rows = db.execute(
        select(NursingNote)
        .where(NursingNote.patient_id == patient_id)
        .order_by(NursingNote.created_at.desc(), NursingNote.id.desc())
    ).scalars().all()
    return [
        {
            "id": row.id,
            "patient_id": row.patient_id,
            "nurse_id": row.nurse_id,
            "note": row.note,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.post("/patients/{patient_id}/notes", status_code=201)
def add_note(
    patient_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Add a nursing note for an assigned patient."""
    if user.nurse is None:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Nurse profile required."})
    note = nurse_service.create_nursing_note(
        db, patient_id, user.nurse.id, body.get("note"), actor=user
    )
    return {"id": note.id, "status": "ok"}


@router.get("/patients/{patient_id}/care-records/pdf")
def care_records_pdf(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.NURSE)),
):
    """Authenticated nursing care report (assigned patients only)."""
    from fastapi import Response

    from app.pdf.generator import build_nursing_care_pdf

    assert_can_access_patient(db, user, patient_id)
    content = build_nursing_care_pdf(db, patient_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="nursing-care-{patient_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )
