"""Authenticated medical-report upload, listing and download."""
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.rbac import assert_can_access_patient
from app.db.models.users import Role, User
from app.db.session import get_db
from app.services import report_service, scheduling_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/patients/{patient_id}", status_code=201)
def upload_report(
    patient_id: int,
    request: Request,
    title: str = Form(..., max_length=160),
    report_type: str = Form("OTHER", max_length=60),
    description: str | None = Form(None),
    report_date: date | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.ADMIN)),
):
    """Upload one PDF/PNG/JPEG report into private server storage."""
    return report_service.upload_report(
        db,
        patient_id=patient_id,
        user=user,
        title=title,
        report_type=report_type,
        description=description,
        report_date=report_date or scheduling_service.local_today(),
        upload=file,
        request=request,
    )


@router.get("/patients/{patient_id}")
def list_patient_reports(
    patient_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.DOCTOR, Role.NURSE, Role.ADMIN)),
):
    """List report metadata for an authorized patient."""
    assert_can_access_patient(db, user, patient_id)
    return report_service.list_reports(db, patient_id)


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.PATIENT, Role.DOCTOR, Role.NURSE, Role.ADMIN)
    ),
):
    """Stream an authorized report file; the storage path is never exposed."""
    return report_service.download_response(db, report_id, user, request)
