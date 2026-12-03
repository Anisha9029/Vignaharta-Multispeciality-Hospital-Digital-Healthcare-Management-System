"""Phase H tests: fitted ML pipeline, guarded retraining and model artifacts."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient
from sklearn.pipeline import Pipeline
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.clinical import Appointment, AppointmentStatus, Department
from app.db.models.system import LabelledRecord, ModelTrainingRun
from app.db.models.users import DoctorProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.main import app
from app.ml import predict
from app.ml.synthetic import generate
from app.ml.train import train
from app.services import auth_service

PASSWORD = "Pass@0703"


@pytest.fixture
def artifacts(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "ml_artifacts_dir", str(tmp_path / "artifacts"))
    monkeypatch.setattr(settings, "ml_synthetic_threshold", 400)
    monkeypatch.setattr(settings, "ml_min_new_records", 20)
    predict.clear_model_cache()
    yield tmp_path / "artifacts"
    predict.clear_model_cache()


@pytest.fixture
def api_env(tmp_path: Path, artifacts, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'phase_h.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    admin = User(
        public_id="VMH-H-A",
        username="admin_h",
        password_hash=auth_service.hash_password(PASSWORD),
        full_name="Admin H",
        role=Role.ADMIN,
        is_active=True,
        is_demo=True,
    )
    doctor_user = User(
        public_id="VMH-H-D",
        username="doctor_h",
        password_hash=auth_service.hash_password(PASSWORD),
        full_name="Doctor H",
        role=Role.DOCTOR,
        is_active=True,
        is_demo=True,
    )
    patient_user = User(
        public_id="VMH-H-P",
        username="patient_h",
        password_hash=auth_service.hash_password(PASSWORD),
        full_name="Patient H",
        role=Role.PATIENT,
        is_active=True,
        is_demo=True,
    )
    db.add_all([admin, doctor_user, patient_user])
    db.flush()

    department = Department(name="General Medicine", is_active=True)
    db.add(department)
    db.flush()
    doctor = DoctorProfile(
        user_id=doctor_user.id,
        doctor_id="VMH-DOC-H",
        department_id=department.id,
        is_available=True,
    )
    patient = PatientProfile(
        user_id=patient_user.id, patient_id="VMH-PAT-H", gender="F"
    )
    db.add_all([doctor, patient])
    db.flush()

    now = datetime.utcnow()
    appointments = []
    for index in range(20):
        appt = Appointment(
            appointment_id=f"APT-H-{index:03d}",
            patient_id=patient.id,
            doctor_id=doctor.id,
            department_id=department.id,
            slot_start=now + timedelta(days=index + 1, hours=10),
            status=AppointmentStatus.COMPLETED,
            created_at=now - timedelta(days=10),
            updated_at=now - timedelta(days=10),
        )
        appointments.append(appt)
    db.add_all(appointments)
    db.flush()
    db.add_all([
        LabelledRecord(
            appointment_id=appt.id,
            outcome="no_show" if index % 3 == 0 else "attended",
            counted=False,
        )
        for index, appt in enumerate(appointments)
    ])
    db.commit()

    token = auth_service.login(db, admin.username, PASSWORD)["access_token"]
    app.dependency_overrides[get_db] = lambda: factory()
    client = TestClient(app)
    yield {
        "client": client,
        "db_factory": factory,
        "tokens": {"admin": token},
        "appointments": appointments,
    }
    app.dependency_overrides.pop(get_db, None)
    db.close()
    engine.dispose()


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_train_uses_fitted_pipeline_and_writes_review_artifacts(artifacts: Path):
    result = train(generate(n_rows=320, seed=41), seed=41)

    model = joblib.load(artifacts / "production" / "model.joblib")
    assert isinstance(model, Pipeline)
    assert {"features", "prep", "clf"}.issubset(model.named_steps)
    assert result["metrics"]["roc_auc"] is not None

    production = artifacts / "production"
    evaluation = json.loads((production / "evaluation.json").read_text(encoding="utf-8"))
    assert evaluation["precision_recall_curve"]["points"]
    assert evaluation["baselines"]["majority_class"]["name"] == "majority_class"
    assert evaluation["decision_support_only"] is True
    assert "Data provenance" in (production / "model_card.md").read_text(encoding="utf-8")
    plots = sorted(p.name for p in (production / "plots").glob("*.png"))
    assert len(plots) >= 4
    assert not (artifacts / "production.previous").exists()  # no previous model to back up

    scored = predict.predict_no_show(
        {
            "booking_lead_days": 5,
            "patient_history_count": 1,
            "age": 35,
            "department": "Cardiology",
            "same_hour_conflict": 0,
            "slot_start": datetime(2026, 12, 10, 10, 0),
        }
    )
    assert scored is not None and 0.0 <= scored["probability"] <= 1.0
    assert scored["decision_support_only"] is True


def test_retraining_guard_blocks_below_threshold(api_env):
    factory = api_env["db_factory"]
    db = factory()
    records = db.execute(select(LabelledRecord).order_by(LabelledRecord.id).limit(19)).scalars().all()
    for record in records:
        record.counted = True
    db.commit()
    db.close()

    response = api_env["client"].post(
        "/api/v1/ml/train", headers=auth(api_env["tokens"]["admin"])
    )
    assert response.status_code == 409
    detail = response.json()["error"]
    assert detail["code"] == "INSUFFICIENT_LABELLED_RECORDS"
    assert detail["pending_labelled_records"] == 1
    assert detail["min_new_records"] == 20


def test_successful_retraining_promotes_and_consumes_labels(api_env, artifacts: Path):
    client = api_env["client"]
    headers = auth(api_env["tokens"]["admin"])

    status = client.get("/api/v1/ml/status", headers=headers)
    assert status.status_code == 200, status.text
    assert status.json()["pending_labelled_records"] == 20
    assert status.json()["retraining_ready"] is True

    result = client.post("/api/v1/ml/train", headers=headers)
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["real_labelled_rows"] == 20
    assert body["metrics"]["n_rows"] >= 420

    after = client.get("/api/v1/ml/status", headers=headers).json()
    assert after["pending_labelled_records"] == 0
    assert after["last_training_run"]["status"] == "succeeded"
    assert after["last_training_run"]["promoted"] is True
    assert after["model_card_available"] is True

    card = client.get("/api/v1/ml/model-card", headers=headers)
    assert card.status_code == 200 and "Model card" in card.text
    plot_name = after["plots_available"][0]
    plot = client.get(f"/api/v1/ml/plots/{plot_name}", headers=headers)
    assert plot.status_code == 200 and plot.headers["content-type"] == "image/png"

    db = api_env["db_factory"]()
    counted = db.query(LabelledRecord).filter(LabelledRecord.counted.is_(True)).count()
    runs = db.execute(select(ModelTrainingRun)).scalars().all()
    assert counted == 20
    assert len(runs) == 1 and runs[0].status == "succeeded"
    db.close()

    # The same labels cannot trigger a second automatic retraining.
    second = client.post("/api/v1/ml/train", headers=headers)
    assert second.status_code == 409
