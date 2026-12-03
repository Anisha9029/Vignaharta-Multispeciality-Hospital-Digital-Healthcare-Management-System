"""Append-only audit logging."""
from fastapi import Request
from sqlalchemy.orm import Session

from app.db.models.system import AuditLog


def log_audit(
    db: Session,
    *,
    action: str,
    user_id: int | None = None,
    user_role: str | None = None,
    entity: str | None = None,
    entity_id: str | int | None = None,
    outcome: str = "SUCCESS",
    detail: str | None = None,
    request: Request | None = None,
) -> None:
    ip = None
    if request is not None:
        forwarded = request.headers.get("x-forwarded-for")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else None)
    db.add(
        AuditLog(
            user_id=user_id,
            user_role=user_role,
            action=action,
            entity=entity,
            entity_id=str(entity_id) if entity_id is not None else None,
            ip_address=ip,
            outcome=outcome,
            detail=detail,
        )
    )
    db.commit()
