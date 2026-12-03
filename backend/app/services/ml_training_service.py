"""Controlled ML retraining from verified, labelled real outcomes.

This service deliberately exports derived features only. No name, mobile
number, address, date of birth or raw medical record is ever placed in a
training dataframe. Every real row is marked ``is_synthetic=0`` so provenance
stays explicit.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models.clinical import Appointment, Department
from app.db.models.system import LabelledRecord, ModelRegistry, ModelTrainingRun
from app.db.models.users import DoctorProfile, PatientProfile

OUTCOME_TO_LABEL = {"no_show": 1, "attended": 0}


class RetrainingNotReady(Exception):
    """Raised when the verified-label threshold has not been met."""

    def __init__(self, pending: int, required: int):
        self.pending = pending
        self.required = required
        super().__init__(
            f"Retraining requires {required} newly labelled real outcomes; only {pending} are pending."
        )


class TrainingFailed(Exception):
    """Raised after a failed run has been recorded and the last model preserved."""


def pending_labelled_count(db: Session) -> int:
    """Number of verified outcomes not yet included in a promoted model."""
    return int(
        db.query(LabelledRecord)
        .filter(LabelledRecord.counted.is_(False), LabelledRecord.outcome.in_(OUTCOME_TO_LABEL))
        .count()
    )


def total_labelled_count(db: Session) -> int:
    return int(
        db.query(LabelledRecord)
        .filter(LabelledRecord.outcome.in_(OUTCOME_TO_LABEL))
        .count()
    )


def latest_training_run(db: Session) -> dict | None:
    run = db.execute(
        select(ModelTrainingRun).order_by(ModelTrainingRun.started_at.desc(), ModelTrainingRun.id.desc())
    ).scalars().first()
    if run is None:
        return None
    return {
        "id": run.id,
        "version": run.version,
        "status": run.status,
        "reason": run.reason,
        "labelled_count": run.labelled_count,
        "promoted": run.promoted,
        "metrics": run.metrics,
        "error": run.error,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }


def _age_at(patient: PatientProfile | None, when: datetime) -> float:
    if patient is None or patient.date_of_birth is None:
        return float("nan")
    return max(0.0, float((when - patient.date_of_birth).days / 365.25))


def labelled_training_frame(db: Session) -> tuple[pd.DataFrame, int]:
    """Build a de-identified dataframe from every verified labelled outcome."""
    records = db.execute(
        select(LabelledRecord, Appointment)
        .join(Appointment, Appointment.id == LabelledRecord.appointment_id)
        .where(LabelledRecord.outcome.in_(OUTCOME_TO_LABEL))
        .order_by(Appointment.slot_start)
    ).all()
    if not records:
        return pd.DataFrame(), 0

    patient_ids = {appointment.patient_id for _, appointment in records}
    patients = {
        row.id: row
        for row in db.execute(select(PatientProfile).where(PatientProfile.id.in_(patient_ids))).scalars()
    }
    doctor_ids = {appointment.doctor_id for _, appointment in records}
    doctors = {
        row.id: row
        for row in db.execute(select(DoctorProfile).where(DoctorProfile.id.in_(doctor_ids))).scalars()
    }
    department_ids = {
        appointment.department_id
        for _, appointment in records
        if appointment.department_id is not None
    }
    departments = {
        row.id: row.name
        for row in db.execute(select(Department).where(Department.id.in_(department_ids))).scalars()
    }

    # Prior no-show history is computed from the same verified outcome table.
    prior_counts: dict[int, int] = {}
    for labelled, appointment in records:
        key = appointment.patient_id
        prior_counts[key] = prior_counts.get(key, 0) + (1 if OUTCOME_TO_LABEL[labelled.outcome] == 1 else 0)

    rows: list[dict] = []
    history_running: dict[int, int] = {}
    for labelled, appointment in records:
        patient = patients.get(appointment.patient_id)
        doctor = doctors.get(appointment.doctor_id)
        department_name = departments.get(appointment.department_id) or "General Medicine"
        booked_at = appointment.created_at or appointment.slot_start
        lead = max(0, int((appointment.slot_start.date() - booked_at.date()).days))
        history = history_running.get(appointment.patient_id, 0)
        history_running[appointment.patient_id] = history + 1
        conflict = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == appointment.doctor_id,
                Appointment.id != appointment.id,
                Appointment.slot_start >= appointment.slot_start,
                Appointment.slot_start < appointment.slot_start.replace(minute=0, second=0, microsecond=0),
            )
            .count()
        )
        slot = appointment.slot_start
        rows.append(
            {
                "appointment_id": f"REAL-{appointment.id}",
                "patient_key": f"REAL-PAT-{appointment.patient_id}",
                "booked_at": booked_at,
                "slot_start": slot,
                "department": department_name,
                "doctor_id": doctor.doctor_id if doctor else "REAL-DOC-UNKNOWN",
                "booking_lead_days": lead,
                "patient_history_count": history,
                "previous_no_shows": min(prior_counts.get(appointment.patient_id, 0), history + 1),
                "age": _age_at(patient, slot),
                "gender": (patient.gender or "Unknown") if patient else "Unknown",
                # These fields are not recorded for historical real appointments.
                # Leaving them missing makes the pipeline imputation explicit.
                "distance_band": None,
                "appointment_type": "FOLLOW_UP" if appointment.is_follow_up else "NEW",
                "reminder_sent": None,
                "same_hour_conflict": conflict,
                "day_of_week": slot.strftime("%A"),
                "hour_bucket": "MORNING" if slot.hour < 12 else "AFTERNOON" if slot.hour < 16 else "EVENING",
                "month": slot.month,
                "is_synthetic": 0,
                "no_show": OUTCOME_TO_LABEL[labelled.outcome],
            }
        )
        # A row's own label should not be counted as its own prior no-show.
        if OUTCOME_TO_LABEL[labelled.outcome] == 1:
            prior_counts[appointment.patient_id] = max(0, prior_counts.get(appointment.patient_id, 0) - 1)

    return pd.DataFrame(rows), len(rows)


def retrain_model(db: Session, user, *, force: bool = False) -> dict:
    """Build, evaluate, promote and register a guarded retraining run."""
    from app.core.audit import log_audit
    from app.core.config import settings
    from app.ml import synthetic
    from app.ml.train import restore_previous_production, train as train_fn

    pending = pending_labelled_count(db)
    required = settings.ml_min_new_records
    reason = "admin_force" if force else "new_labels_threshold"
    if pending < required and not force:
        raise RetrainingNotReady(pending, required)

    synthetic_df = synthetic.generate(
        n_rows=settings.ml_synthetic_threshold, seed=settings.ml_random_seed
    )
    real_df, real_count = labelled_training_frame(db)
    frames = [synthetic_df]
    if not real_df.empty:
        frames.append(real_df)
    df = pd.concat(frames, ignore_index=True)

    run = ModelTrainingRun(
        version=f"pending-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
        status="running",
        reason=reason,
        labelled_count=pending,
        triggered_by=user.id,
    )
    db.add(run)
    db.flush()
    run_id = run.id

    try:
        result = train_fn(df, seed=settings.ml_random_seed)
    except Exception as exc:  # noqa: BLE001 - the run must be audit-visible
        run.status = "failed"
        run.error = str(exc)[:500]
        run.finished_at = datetime.utcnow()
        db.commit()
        log_audit(db, action="ML_TRAIN_FAILED", user_id=user.id, user_role=user.role.value, detail=str(exc)[:200])
        db.commit()
        raise TrainingFailed(str(exc)) from exc

    run.version = result["version"]
    run.status = "succeeded"
    run.metrics = result["metrics"]
    run.promoted = True
    run.finished_at = datetime.utcnow()

    db.execute(update(ModelRegistry).where(ModelRegistry.status == "active").values(status="archived"))
    exists = db.execute(
        select(ModelRegistry).where(ModelRegistry.version == result["version"])
    ).scalar_one_or_none()
    if exists is None:
        db.add(
            ModelRegistry(
                version=result["version"],
                task="no_show",
                metrics=result["metrics"],
                status="active",
                trained_by=user.id,
                trained_at=datetime.utcnow(),
            )
        )
    else:
        exists.metrics = result["metrics"]
        exists.status = "active"
        exists.trained_by = user.id
        exists.trained_at = datetime.utcnow()

    db.execute(
        update(LabelledRecord)
        .where(LabelledRecord.counted.is_(False), LabelledRecord.outcome.in_(list(OUTCOME_TO_LABEL)))
        .values(counted=True, training_run_id=run_id)
    )
    log_audit(db, action="ML_TRAIN", user_id=user.id, user_role=user.role.value, detail=result["version"])
    try:
        db.commit()
    except Exception:
        restore_previous_production()
        raise
    return {
        **result,
        "pending_labelled_records_before": pending,
        "min_new_records": required,
        "real_labelled_rows": real_count,
        "reason": reason,
    }
