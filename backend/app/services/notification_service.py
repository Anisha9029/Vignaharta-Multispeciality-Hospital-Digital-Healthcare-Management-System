"""Notification creation + in-app delivery helpers (email/SMS are local stubs)."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models.clinical import Appointment
from app.db.models.system import Notification
from app.db.models.users import PatientProfile


def notify(
    db: Session,
    user_id: int,
    title: str,
    body: str,
    category: str | None = None,
    link: str | None = None,
    dedupe_key: str | None = None,
) -> Notification:
    """Create an in-app notification.

    When ``dedupe_key`` is supplied, a notification for the same user and key is
    returned instead of creating a duplicate. This prevents repeated alert
    messages when a request is retried or a page refreshes.
    """
    if dedupe_key:
        existing = db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.dedupe_key == dedupe_key,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing

    n = Notification(
        user_id=user_id,
        title=title,
        body=body,
        category=category,
        link=link,
        dedupe_key=dedupe_key,
    )
    db.add(n)
    try:
        db.commit()
    except IntegrityError:
        # A concurrent request inserted the same dedupe_key first.
        db.rollback()
        existing = db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.dedupe_key == dedupe_key,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing
        raise
    db.refresh(n)
    return n


def notify_once(
    db: Session,
    user_id: int,
    title: str,
    body: str,
    category: str | None = None,
    link: str | None = None,
    dedupe_key: str | None = None,
) -> Notification:
    """Alias for ``notify`` that documents the de-duplication intent."""
    return notify(db, user_id, title, body, category=category, link=link, dedupe_key=dedupe_key)


def notify_appointment_update(db: Session, appointment: Appointment, message: str) -> None:
    patient = db.get(PatientProfile, appointment.patient_id)
    if patient is None:
        return
    notify(
        db,
        patient.user_id,
        "Appointment update",
        message,
        category="appointment",
        link=f"/patient/appointments/{appointment.appointment_id}",
        dedupe_key=f"appointment:{appointment.appointment_id}:{appointment.status.value}",
    )


def unread_count(db: Session, user_id: int) -> int:
    return (
        db.execute(
            select(Notification.id).where(
                Notification.user_id == user_id, Notification.is_read.is_(False)
            )
        )
        .scalars()
        .all()
    ).__len__()
