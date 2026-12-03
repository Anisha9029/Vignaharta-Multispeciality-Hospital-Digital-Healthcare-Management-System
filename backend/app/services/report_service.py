"""Secure medical-report storage, authorization and authenticated downloads.

Uploaded files are never served from a static route and never addressed by a
client-supplied path. The database stores only a server-generated basename;
the original filename is retained for display after sanitization.
"""
from __future__ import annotations

import os
import re
import uuid
from datetime import date
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.ids import new_id
from app.core.rbac import can_access_patient
from app.db.models.clinical import MedicalReport
from app.db.models.users import Role, User

# Allowlist is checked against both the extension and the declared MIME type.
ALLOWED_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
_UNSAFE_NAME = re.compile(r"[\x00-\x1f\x7f/\\]")


def storage_root() -> Path:
    root = Path(settings.storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe_display_name(name: str | None, fallback: str = "report") -> str:
    """Strip directories, control characters and quotes from a display name."""
    cleaned = _UNSAFE_NAME.sub("-", (name or "").strip())
    cleaned = cleaned.replace('"', "").replace(";", "").strip(" .")
    if not cleaned:
        cleaned = fallback
    return cleaned[:200]


def _content_disposition(filename: str) -> str:
    # ASCII fallback plus RFC 5987 encoding for non-ASCII characters.
    ascii_name = filename.encode("ascii", "ignore").decode("ascii") or "report"
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{filename}'


def _serialize(row: MedicalReport) -> dict:
    return {
        "report_id": row.report_id,
        "title": row.title,
        "report_type": row.report_type,
        "category": row.category,
        "description": row.description,
        "report_date": row.report_date.isoformat(),
        "original_filename": row.original_filename,
        "file_size": row.file_size,
        "mime_type": row.mime_type,
        "is_generated": bool(row.is_generated),
        "uploaded_by": row.uploaded_by,
        "doctor_name": (
            row.doctor.user.full_name
            if row.doctor and row.doctor.user else None
        ),
    }


def list_reports(db: Session, patient_id: int) -> list[dict]:
    rows = db.execute(
        select(MedicalReport)
        .where(MedicalReport.patient_id == patient_id)
        .order_by(MedicalReport.report_date.desc(), MedicalReport.id.desc())
    ).scalars().all()
    return [_serialize(row) for row in rows]


def upload_report(
    db: Session,
    *,
    patient_id: int,
    user: User,
    title: str,
    report_type: str | None,
    description: str | None,
    report_date: date,
    upload: UploadFile,
    request=None,
) -> dict:
    """Validate and persist one report file for an authorized patient."""
    if not can_access_patient(db, user, patient_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Record not found."},
        )

    original = _safe_display_name(upload.filename)
    suffix = Path(original).suffix.lower()
    if suffix not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "FILE_TYPE_NOT_ALLOWED",
                "message": "Only PDF, PNG and JPEG files can be uploaded.",
            },
        )
    declared_type = (upload.content_type or "").split(";")[0].strip().lower()
    if declared_type != ALLOWED_TYPES[suffix]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "MIME_MISMATCH",
                "message": "The file's declared type does not match its extension.",
            },
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    root = storage_root()
    token = uuid.uuid4().hex
    temp_path = root / f".{token}.part"
    report_id = new_id(db, "report")
    final_name = f"{report_id}_{token}{suffix}"
    final_path = root / final_name
    written = 0

    try:
        with temp_path.open("xb") as handle:
            while True:
                chunk = upload.file.read(64 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail={
                            "code": "FILE_TOO_LARGE",
                            "message": f"Files must be {settings.max_upload_mb} MB or smaller.",
                        },
                    )
                handle.write(chunk)
        if written == 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "EMPTY_FILE", "message": "The uploaded file is empty."},
            )
        os.replace(temp_path, final_path)
    except Exception:
        temp_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise

    doctor_id = user.doctor.id if user.role == Role.DOCTOR and user.doctor else None
    row = MedicalReport(
        report_id=report_id,
        patient_id=patient_id,
        uploaded_by=user.id,
        title=_safe_display_name(title, "Medical report"),
        report_type=(report_type or "OTHER").strip()[:60],
        description=(description or "").strip()[:1000] or None,
        stored_path=final_name,
        mime_type=declared_type,
        report_date=report_date,
        original_filename=original,
        file_size=written,
        doctor_id=doctor_id,
        is_generated=False,
        category=(report_type or "OTHER").strip()[:60],
    )
    try:
        db.add(row)
        db.commit()
        db.refresh(row)
    except Exception:
        final_path.unlink(missing_ok=True)
        db.rollback()
        raise

    log_audit(
        db,
        action="MEDICAL_REPORT_UPLOADED",
        user_id=user.id,
        user_role=user.role.value if hasattr(user.role, "value") else str(user.role),
        entity="medical_report",
        entity_id=row.report_id,
        detail=f"{row.mime_type}, {written} bytes",
        request=request,
    )
    return _serialize(row)


def _may_download(db: Session, user: User, row: MedicalReport) -> bool:
    if user.role == Role.ADMIN:
        return True
    if user.role not in (
        Role.PATIENT, Role.DOCTOR, Role.NURSE,
    ):
        return False
    return can_access_patient(db, user, row.patient_id)


def download_response(
    db: Session, report_id: str, user: User, request=None
) -> FileResponse:
    """Return an authorized FileResponse without exposing the storage path."""
    row = db.execute(
        select(MedicalReport).where(MedicalReport.report_id == report_id)
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Report not found."},
        )
    if not _may_download(db, user, row):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Report not found."},
        )

    stored = row.stored_path or ""
    if Path(stored).name != stored or stored.startswith("."):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FILE_MISSING", "message": "Report file is unavailable."},
        )
    root = storage_root()
    path = (root / stored).resolve()
    if path.parent != root or not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FILE_MISSING", "message": "Report file is unavailable."},
        )

    display = _safe_display_name(row.original_filename, row.title)
    suffix = Path(display).suffix.lower()
    if suffix not in ALLOWED_TYPES:
        suffix = Path(row.stored_path).suffix.lower()
        if suffix not in ALLOWED_TYPES:
            suffix = ".pdf"
        display = f"{Path(display).stem}{suffix}"

    log_audit(
        db,
        action="MEDICAL_REPORT_DOWNLOADED",
        user_id=user.id,
        user_role=user.role.value if hasattr(user.role, "value") else str(user.role),
        entity="medical_report",
        entity_id=row.report_id,
        request=request,
    )
    return FileResponse(
        path,
        media_type=row.mime_type or ALLOWED_TYPES[suffix],
        headers={
            "Content-Disposition": _content_disposition(display),
            "X-Content-Type-Options": "nosniff",
        },
    )
