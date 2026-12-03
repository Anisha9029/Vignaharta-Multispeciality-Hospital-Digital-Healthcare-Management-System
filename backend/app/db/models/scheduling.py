"""Staff scheduling: nurse rosters, nurse leave and pharmacy queue."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Boolean, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class NurseSchedule(TimestampMixin, Base):
    __tablename__ = "nurse_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nurse_id: Mapped[int] = mapped_column(ForeignKey("nurses.id"), nullable=False, index=True)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Monday
    shift: Mapped[str] = mapped_column(String(16), nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    ward: Mapped[str | None] = mapped_column(String(64), nullable=True)
    break_start: Mapped[str | None] = mapped_column(String(5), nullable=True)
    break_end: Mapped[str | None] = mapped_column(String(5), nullable=True)
    max_patients: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)


class NurseLeave(Base):
    __tablename__ = "nurse_leaves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nurse_id: Mapped[int] = mapped_column(ForeignKey("nurses.id"), nullable=False, index=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False
    )


class PharmacyQueue(TimestampMixin, Base):
    """One queue row per prescription; created atomically when a prescription is issued."""
    __tablename__ = "pharmacy_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id"), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="PENDING", nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
