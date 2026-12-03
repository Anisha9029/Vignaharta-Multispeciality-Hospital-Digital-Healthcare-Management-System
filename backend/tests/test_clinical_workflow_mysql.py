"""Live MySQL verification for the clinical workflow upgrade.

These tests run against the real ``vmh_hms`` database (the same one the app
uses). They are intentionally read-only where the workflow already has data,
so re-running them can never corrupt patient records. The only writes are
schema assertions and non-destructive reads.
"""
from __future__ import annotations

from sqlalchemy import select, text

from fastapi.testclient import TestClient

from app.db.models.clinical import Appointment, Consultation, PatientAssignment
from app.db.models.users import DoctorProfile, PatientProfile, User
from app.main import app

client = TestClient(app)


def _token(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _doctor1(db) -> DoctorProfile:
    user = db.execute(select(User).where(User.username == "doctor1")).scalar_one()
    return db.execute(select(DoctorProfile).where(DoctorProfile.user_id == user.id)).scalar_one()


def test_live_schema_contains_clinical_workflow_columns(db):
    """The additive migration must be applied to the live database."""
    engine = db.get_bind()
    with engine.connect() as conn:
        tables = {row[0] for row in conn.execute(text("show tables"))}
        assert "nursing_care_records" in tables

        consultation_cols = {row[0] for row in conn.execute(text("show columns from consultations"))}
        assert {"symptom_duration", "advice", "amended_at", "amendment_reason"} <= consultation_cols

        vitals_cols = {row[0] for row in conn.execute(text("show columns from vitals"))}
        assert {"encounter_id", "original_values", "edited_at", "edited_by", "notified_at"} <= vitals_cols

        notification_cols = {row[0] for row in conn.execute(text("show columns from notifications"))}
        assert "dedupe_key" in notification_cols


def test_live_doctor_my_patients_returns_real_treated_patients(db, doctor_token):
    doctor = _doctor1(db)
    expected = {
        pid
        for pid in db.execute(
            select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id)
        ).scalars().all()
    }
    assert expected, "expected the seeded doctor to have real appointments"

    response = client.get("/api/v1/doctors/me/patients", headers=_token(doctor_token))
    assert response.status_code == 200, response.text
    rows = response.json()
    assert rows, "My Patients must not be empty for a doctor with treated patients"
    returned = {row["patient_id"] for row in rows}
    assert returned & expected
    for row in rows:
        assert row["appointment_count"] >= 0
        assert "nurses" in row


def test_live_doctor_reads_real_vitals_and_history(db, doctor_token):
    doctor = _doctor1(db)
    patient_id = db.execute(
        select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id).limit(1)
    ).scalar_one()

    vitals = client.get(
        f"/api/v1/doctors/patients/{patient_id}/vitals", headers=_token(doctor_token)
    )
    assert vitals.status_code == 200, vitals.text
    payload = vitals.json()
    assert payload["patient_id"] == patient_id
    assert isinstance(payload["readings"], list)

    history = client.get(
        f"/api/v1/doctors/patients/{patient_id}/history", headers=_token(doctor_token)
    )
    assert history.status_code == 200
    body = history.json()
    assert body["patient"]["id"] == patient_id
    assert "consultations" in body
    assert "care_records" in body
    assert "nursing_notes" in body


def test_live_consultation_pdf_for_real_encounter(db, doctor_token):
    consultation = db.execute(select(Consultation).limit(1)).scalar_one_or_none()
    if consultation is None:
        import pytest

        pytest.skip("no consultations in the live database")
    response = client.get(
        f"/api/v1/consultation/patients/{consultation.patient_id}/consultations/{consultation.id}/pdf",
        headers=_token(doctor_token),
    )
    assert response.status_code == 200, response.text
    assert response.content.startswith(b"%PDF")


def test_live_doctor_history_pdf(db, doctor_token):
    doctor = _doctor1(db)
    patient_id = db.execute(
        select(Appointment.patient_id).where(Appointment.doctor_id == doctor.id).limit(1)
    ).scalar_one()
    response = client.get(
        f"/api/v1/doctors/patients/{patient_id}/history/pdf", headers=_token(doctor_token)
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_live_patient_history_is_self_scoped(db, patient_token):
    profile = db.execute(
        select(PatientProfile).join(User, PatientProfile.user_id == User.id).where(
            User.username == "patient1"
        )
    ).scalar_one()
    response = client.get("/api/v1/patients/me/medical-history", headers=_token(patient_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["patient"]["id"] == profile.id


def test_live_vital_thresholds_are_documented(admin_token):
    response = client.get("/api/v1/admin/vital-thresholds", headers=_token(admin_token))
    assert response.status_code == 200
    thresholds = response.json()["thresholds"]
    assert thresholds["bp_systolic"]["max"] == 140
    assert thresholds["spo2"]["min"] == 94
    assert "temperature_c" in thresholds


def test_live_duplicate_report_is_read_only(admin_token):
    response = client.get("/api/v1/admin/clinical-duplicates", headers=_token(admin_token))
    assert response.status_code == 200
    body = response.json()
    assert body["read_only"] is True
    assert body["destructive_action_taken"] is False
    assert body["requires_user_approval_for_cleanup"] is True


def test_live_nurse_assignment_and_care_records_read(db, nurse_token):
    assignments = client.get("/api/v1/nurse/assignments", headers=_token(nurse_token))
    assert assignments.status_code == 200
    rows = assignments.json()
    assert rows
    patient_id = rows[0]["patient_id"]
    records = client.get(
        f"/api/v1/nurse/patients/{patient_id}/care-records", headers=_token(nurse_token)
    )
    assert records.status_code == 200
    assert isinstance(records.json(), list)


def test_live_doctor_vital_notification_dedupe_rows(db):
    """Existing alert rows must be unique per (user, dedupe) pair."""
    from app.db.models.system import Notification

    rows = db.execute(
        select(Notification.dedupe_key).where(Notification.dedupe_key.is_not(None))
    ).scalars().all()
    pairs = [
        (row.user_id, row.dedupe_key)
        for row in db.execute(
            select(Notification).where(Notification.dedupe_key.is_not(None))
        ).scalars().all()
    ]
    assert len(pairs) == len(set(pairs)), "duplicate notification dedupe keys exist"
