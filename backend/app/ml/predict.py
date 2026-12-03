"""Load the trained Random Forest and score real appointment context.

The score is decision support only. It never cancels, rejects or changes an
appointment; features are derived from stored records and any imputation is
reported in ``feature_notes``.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy import select

from app.core.config import settings
from app.db.models.system import MlPrediction, ModelRegistry
from app.db.session import SessionLocal
from app.ml.features import build_matrix, top_factors
from app.ml.pipeline import raw_frame
from app.services.scheduling_service import local_now

_cache: dict = {}

LIMITATIONS = [
    "Decision support only — never use this score to auto-cancel or reject an appointment.",
    "Trained on synthetic appointment data, not verified hospital outcomes.",
    "Reported feature scores are the model's global importances, not a case-specific causal explanation.",
    "The model estimates no-show likelihood; it does not diagnose or assess clinical urgency.",
]


def band_for(probability: float) -> str:
    if probability < 0.34:
        return "Low"
    if probability < 0.67:
        return "Medium"
    return "High"


def _load_model() -> tuple | None:
    if "model" in _cache:
        return _cache["model"]
    base = Path(settings.ml_artifacts_dir) / "production"
    model_path = base / "model.joblib"
    if not model_path.exists():
        return None
    model = joblib.load(model_path)
    features = json.loads((base / "feature_names.json").read_text())
    metrics = {}
    metrics_path = base / "metrics.json"
    if metrics_path.exists():
        metrics = json.loads(metrics_path.read_text())
    _cache["model"] = (model, features, metrics)
    return _cache["model"]


def clear_model_cache() -> None:
    """Drop the cached artifact after a new model is promoted."""
    _cache.pop("model", None)


def predict_no_show(
    features_row: dict, *, model_version: str | None = None, trained_at: str | None = None
) -> dict | None:
    loaded = _load_model()
    if loaded is None:
        return None
    model, feature_names, metrics = loaded
    row = pd.DataFrame([features_row])

    # New artifacts are a single fitted Pipeline: pass raw columns and let its
    # own preprocessing do the work. Legacy bare RF artifacts still work via a
    # feature-aligned matrix for backward compatibility.
    is_pipeline = hasattr(model, "named_steps") and "prep" in model.named_steps
    if is_pipeline:
        X = raw_frame(row)
        estimator = model.named_steps["clf"]
    else:
        X, _ = build_matrix(row)
        estimator = model
    if is_pipeline:
        # The fitted pipeline expects the raw columns, not its own encoded names.
        X = X[raw_frame(row).columns]
    else:
        for col in feature_names:
            if col not in X.columns:
                X[col] = 0
        X = X[feature_names]
    probability = float(model.predict_proba(X)[0, 1])
    return {
        "probability": probability,
        "band": band_for(probability),
        "factors": top_factors(estimator, feature_names, X.iloc[0]),
        "explanation_type": "global_feature_importance",
        "model_version": model_version or "production",
        "trained_at": trained_at or metrics.get("trained_at"),
        "generated_at": local_now().isoformat(),
        "decision_support_only": True,
        "limitations": LIMITATIONS,
        "feature_notes": features_row.get("_notes", []),
    }


def _age_from_dob(patient, now: datetime) -> int | None:
    dob = getattr(patient, "date_of_birth", None)
    if dob is None:
        return None
    return max(0, int((now - dob).days / 365.25))


def score_appointment(appointment_id: int, db=None) -> dict | None:
    """Build the feature row from real DB context and store the prediction."""
    from app.db.models.clinical import Appointment, AppointmentStatus, Department
    from app.db.models.users import DoctorProfile, PatientProfile

    own_session = db is None
    db = db or SessionLocal()
    try:
        appt = db.get(Appointment, appointment_id)
        if appt is None:
            return None
        now = local_now()
        patient = db.get(PatientProfile, appt.patient_id)
        doctor = db.get(DoctorProfile, appt.doctor_id)
        notes: list[str] = []

        history = (
            db.query(Appointment)
            .filter(
                Appointment.patient_id == appt.patient_id,
                Appointment.id != appt.id,
                Appointment.slot_start < appt.slot_start,
            )
            .count()
        )
        lead = (appt.slot_start.date() - now.date()).days
        age = _age_from_dob(patient, now)
        if age is None:
            age = 40
            notes.append("Age was not recorded; the model's default of 40 was used.")

        department_name = "General Medicine"
        department_id = appt.department_id or (doctor.department_id if doctor else None)
        department = db.get(Department, department_id) if department_id else None
        if department is not None and department.is_active:
            department_name = department.name
        else:
            notes.append("Department was not recorded; the model's default category was used.")

        conflict = (
            db.query(Appointment)
            .filter(
                Appointment.doctor_id == appt.doctor_id,
                Appointment.id != appt.id,
                Appointment.status.in_(
                    [
                        AppointmentStatus.PENDING,
                        AppointmentStatus.CONFIRMED,
                        AppointmentStatus.CHECKED_IN,
                        AppointmentStatus.IN_CONSULTATION,
                        AppointmentStatus.COMPLETED,
                    ]
                ),
                Appointment.slot_start >= appt.slot_start - timedelta(minutes=30),
                Appointment.slot_start <= appt.slot_start + timedelta(minutes=30),
            )
            .count()
        )

        features = {
            "booking_lead_days": max(0, lead),
            "patient_history_count": history,
            "age": age,
            "department": department_name,
            "same_hour_conflict": conflict,
            "slot_start": appt.slot_start,
            "_notes": notes,
        }
        active_version = db.execute(
            select(ModelRegistry.version).where(ModelRegistry.status == "active")
        ).scalars().first()
        out = predict_no_show(features, model_version=active_version)
        if out is None:
            return None

        existing = db.query(MlPrediction).filter(MlPrediction.appointment_id == appointment_id).first()
        if existing:
            existing.model_version = out["model_version"]
            existing.probability = out["probability"]
            existing.band = out["band"]
            existing.factors = out["factors"]
        else:
            db.add(
                MlPrediction(
                    appointment_id=appointment_id,
                    model_version=out["model_version"],
                    probability=out["probability"],
                    band=out["band"],
                    factors=out["factors"],
                )
            )
        db.commit()
        return out
    finally:
        if own_session:
            db.close()
