"""ML endpoints: train, status, predict, active model and admin analysis exports."""
import csv
import io
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_roles
from app.db.models.clinical import Appointment
from app.db.models.system import ModelRegistry
from app.db.models.users import Role, User
from app.db.session import get_db
from app.pdf.generator import build_ml_analysis_pdf
from app.services.ml_training_service import (
    RetrainingNotReady,
    TrainingFailed,
    latest_training_run,
    pending_labelled_count,
    retrain_model,
)

router = APIRouter(prefix="/ml", tags=["ml"])


def _production_dir() -> Path:
    return Path(settings.ml_artifacts_dir) / "production"


def _evaluation() -> dict:
    path = _production_dir() / "evaluation.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail={"code": "NO_EVALUATION", "message": "No evaluation artifact is available."})
    return json.loads(path.read_text())


def _active_version(db: Session) -> str | None:
    row = db.execute(
        select(ModelRegistry.version)
        .where(ModelRegistry.status == "active")
        .order_by(ModelRegistry.trained_at.desc())
    ).scalars().first()
    return row


@router.post("/train")
def train_model(
    force: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    """Retrain with guarded promotion.

    Automatic retraining requires ``MIN_NEW_RECORDS`` newly labelled outcomes.
    An administrator may explicitly force a synthetic-data rebuild; that is
    recorded as an audited training run.
    """
    try:
        return retrain_model(db, user, force=force)
    except RetrainingNotReady as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "INSUFFICIENT_LABELLED_RECORDS",
                "message": f"{exc} An admin may force a synthetic rebuild.",
                "pending_labelled_records": exc.pending,
                "min_new_records": exc.required,
            },
        ) from exc
    except TrainingFailed as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "TRAINING_FAILED", "message": "Training failed; the last good model was preserved."},
        ) from exc


@router.get("/status")
def training_status(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN))):
    active = db.execute(
        select(ModelRegistry).where(ModelRegistry.status == "active").order_by(ModelRegistry.trained_at.desc())
    ).scalars().first()
    prod_dir = _production_dir()
    has_model = (prod_dir / "model.joblib").exists()
    metrics = None
    if has_model and (prod_dir / "metrics.json").exists():
        metrics = json.loads((prod_dir / "metrics.json").read_text())
    from app.ml.predict import LIMITATIONS

    pending = pending_labelled_count(db)
    required = settings.ml_min_new_records
    return {
        "has_model": has_model,
        "active_version": active.version if active else _active_version(db),
        "metrics": metrics or (active.metrics if active else None),
        "evaluation_available": (prod_dir / "evaluation.json").exists(),
        "trained_at": (metrics or {}).get("trained_at"),
        "synthetic_threshold": settings.ml_synthetic_threshold,
        "pending_labelled_records": pending,
        "min_new_records": required,
        "retraining_ready": pending >= required,
        "last_training_run": latest_training_run(db),
        "model_card_available": (prod_dir / "model_card.md").exists(),
        "plots_available": sorted(
            p.name for p in (prod_dir / "plots").glob("*.png")
        ) if (prod_dir / "plots").exists() else [],
        "decision_support_only": True,
        "usage": "On-demand advisory scoring from doctor/admin appointment views; no automatic appointment decisions.",
        "limitations": LIMITATIONS,
    }


@router.get("/model-card")
def model_card(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN))):
    """Admin-only model card generated from the stored evaluation artifacts."""
    path = _production_dir() / "model_card.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail={"code": "NO_MODEL_CARD", "message": "No model card is available."})
    return Response(content=path.read_text(encoding="utf-8"), media_type="text/markdown; charset=utf-8")


@router.get("/plots/{filename}")
def evaluation_plot(
    filename: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    """Admin-only evaluation PNG; filenames are strictly allowlisted."""
    if not filename.endswith(".png") or any(ch in filename for ch in ("/", "\\", "..")):
        raise HTTPException(status_code=400, detail={"code": "INVALID_PLOT", "message": "Invalid plot filename."})
    path = _production_dir() / "plots" / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail={"code": "NO_PLOT", "message": "Plot not found."})
    return Response(content=path.read_bytes(), media_type="image/png")


@router.post("/predict/{appointment_id}")
def predict(appointment_id: str, db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN, Role.DOCTOR))):
    """Score either the public appointment reference or the internal numeric id."""
    appt = db.execute(
        select(Appointment).where(Appointment.appointment_id == appointment_id)
    ).scalar_one_or_none()
    if appt is None and appointment_id.isdigit():
        appt = db.get(Appointment, int(appointment_id))
    if appt is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Appointment not found."})
    from app.ml.predict import score_appointment

    out = score_appointment(appt.id, db)
    if out is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "NO_MODEL", "message": "No model trained yet. Train one from the admin dashboard."},
        )
    return out


@router.get("/active")
def active_model(db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN, Role.DOCTOR))):
    active = db.execute(
        select(ModelRegistry).where(ModelRegistry.status == "active").order_by(ModelRegistry.trained_at.desc())
    ).scalars().first()
    if active is None:
        return {"version": None, "metrics": None}
    return {"version": active.version, "metrics": active.metrics}


@router.get("/evaluation")
def evaluation_report(
    db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN))
):
    """Admin-only actual evaluation artifact; no patient data is returned."""
    evaluation = _evaluation()
    return {
        "version": _active_version(db) or "production",
        "source": "stored evaluation.json",
        "decision_support_only": True,
        **evaluation,
    }


@router.get("/evaluation.csv")
def evaluation_csv(
    db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN))
):
    """Download actual evaluation metrics and importances as CSV."""
    evaluation = _evaluation()
    version = _active_version(db) or "production"
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["section", "key", "value"])
    writer.writerow(["model", "version", version])
    writer.writerow(["model", "algorithm", "RandomForestClassifier"])
    writer.writerow(["model", "decision_support_only", evaluation.get("decision_support_only", True)])
    metrics_path = _production_dir() / "metrics.json"
    training_metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {}
    for key, value in training_metrics.items():
        writer.writerow(["training_metrics", key, value])
    for key, value in evaluation.get("metrics", {}).items():
        writer.writerow(["holdout_metrics", key, value])
    cm = evaluation.get("confusion_matrix", {})
    for key in ("true_negative", "false_positive", "false_negative", "true_positive"):
        writer.writerow(["confusion_matrix", key, cm.get(key)])
    for item in evaluation.get("feature_importance", []):
        writer.writerow(["feature_importance", item.get("feature"), item.get("importance")])
    for name, row in evaluation.get("baselines", {}).items():
        for key in ("accuracy", "precision", "recall", "f1"):
            writer.writerow(["baseline", f"{name}.{key}", row.get(key)])
    for flag in evaluation.get("fairness", {}).get("flags", []):
        writer.writerow(["fairness_flag", flag.get("column"), f"{flag.get('metric')}: {flag.get('gap')}"])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="vmh-ml-evaluation-{version}.csv"'},
    )


@router.get("/report.pdf")
def analysis_report_pdf(
    db: Session = Depends(get_db), user: User = Depends(require_roles(Role.ADMIN))
):
    """Admin-only professional PDF built from stored model artifacts."""
    evaluation = _evaluation()
    metrics_path = _production_dir() / "metrics.json"
    metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {}
    version = _active_version(db) or "production"
    pdf = build_ml_analysis_pdf(metrics, evaluation, version)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="vmh-ml-analysis-{version}.pdf"'},
    )
