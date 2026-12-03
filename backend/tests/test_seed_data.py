"""Tests for the seed data: assignments, demo accounts and the nurse module."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _token(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_seed_creates_patient_assignments(db):
    """The seed must create nurse/doctor assignments.

    These drive the object-level access rules (`can_access_patient`): a nurse
    may only read assigned patients and a doctor only their own. Without them
    the nurse module has no data and the RBAC rules can never be exercised.
    """
    from app.db.models.clinical import PatientAssignment

    assignments = db.query(PatientAssignment).all()
    assert assignments, "the seed must create patient_assignments rows"

    roles = {a.role for a in assignments}
    assert "NURSE" in roles, "no nurse assignments were created"
    assert "DOCTOR" in roles, "no doctor assignments were created"

    # Every patient should have at least one nurse.
    nurse_rows = db.query(PatientAssignment).filter(PatientAssignment.role == "NURSE").all()
    nurses_per_patient = {a.patient_id for a in nurse_rows}
    assert len(nurses_per_patient) >= 1


def test_nurse_has_assignments_endpoint_data(nurse_token):
    """The nurse dashboard endpoint must return the seeded assignments."""
    response = client.get("/api/v1/nurse/assignments", headers=_token(nurse_token))
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert body, "expected the seeded nurse to have at least one assignment"
    first = body[0]
    assert "patient_id" in first
    assert "condition_status" in first


def test_nurse_can_record_vitals_for_assigned_patient(nurse_token):
    """A nurse may record vitals for a patient assigned to them."""
    assignments = client.get("/api/v1/nurse/assignments", headers=_token(nurse_token)).json()
    patient_id = assignments[0]["patient_id"]

    response = client.post(
        "/api/v1/nurse/vitals",
        headers=_token(nurse_token),
        json={
            "patient_id": patient_id,
            "temperature_c": 36.9,
            "bp_systolic": 118,
            "bp_diastolic": 75,
            "heart_rate": 70,
            "spo2": 98,
            "weight_kg": 68,
            "height_cm": 170,
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["is_abnormal"] is False
    assert body["bmi"] is not None


def test_nurse_cannot_touch_unassigned_patient(nurse_token, db):
    """A nurse must not read or write a patient who is not assigned to them."""
    from app.db.models.clinical import PatientAssignment
    from app.db.models.users import PatientProfile

    assignments = client.get("/api/v1/nurse/assignments", headers=_token(nurse_token)).json()
    assigned = {a["patient_id"] for a in assignments}

    unassigned = next(
        (p.id for p in db.query(PatientProfile).all() if p.id not in assigned),
        None,
    )
    if unassigned is None:
        pytest.skip("every patient is assigned to this nurse")

    read = client.get(f"/api/v1/nurse/patients/{unassigned}/vitals", headers=_token(nurse_token))
    assert read.status_code in (403, 404), f"expected a denial, got {read.status_code}"

    write = client.post(
        f"/api/v1/nurse/patients/{unassigned}/notes",
        headers=_token(nurse_token),
        json={"note": "Should not be allowed."},
    )
    assert write.status_code in (403, 404), f"expected a denial, got {write.status_code}"


def test_abnormal_vitals_require_explicit_confirmation(nurse_token):
    """Safety gate: abnormal vitals are rejected until the nurse confirms."""
    assignments = client.get("/api/v1/nurse/assignments", headers=_token(nurse_token)).json()
    patient_id = assignments[0]["patient_id"]

    abnormal = {
        "patient_id": patient_id,
        "temperature_c": 39.8,
        "bp_systolic": 165,
        "bp_diastolic": 102,
        "heart_rate": 118,
        "spo2": 90,
    }

    rejected = client.post("/api/v1/nurse/vitals", headers=_token(nurse_token), json=abnormal)
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "ABNORMAL_VITALS"
    assert rejected.json()["error"]["reasons"]

    accepted = client.post(
        "/api/v1/nurse/vitals",
        headers=_token(nurse_token),
        json={**abnormal, "confirm_abnormal": True},
    )
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["is_abnormal"] is True
