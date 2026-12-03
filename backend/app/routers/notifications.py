"""Notifications: list, unread count, mark read."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models.system import Notification
from app.db.models.users import User
from app.db.session import get_db
from app.schemas.domain import NotificationOut

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(limit: int = 50, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.execute(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(min(limit, 200))
        )
        .scalars()
        .all()
    )
    return {
        "unread": sum(1 for n in rows if not n.is_read),
        "items": [NotificationOut.model_validate(n).model_dump() for n in rows],
    }


@router.post("/mark-read")
def mark_read(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = body.get("ids") or []
    if ids:
        db.query(Notification).filter(
            Notification.id.in_(ids), Notification.user_id == user.id
        ).update({"is_read": True}, synchronize_session=False)
    elif body.get("all"):
        db.query(Notification).filter(
            Notification.user_id == user.id, Notification.is_read.is_(False)
        ).update({"is_read": True}, synchronize_session=False)
    db.commit()
    return {"status": "ok"}
