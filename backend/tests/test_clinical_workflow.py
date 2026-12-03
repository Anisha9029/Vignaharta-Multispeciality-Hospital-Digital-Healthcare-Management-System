"""Clinical workflow acceptance tests (Phases 2-13).

These tests exercise the real HTTP surface using the shared transaction-safe
fixture from ``test_phase_d`` (fresh SQLite schema per test, same models and
services as production). Live-MySQL schema/data verification lives in
``test_clinical_workflow_mysql.py``.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

from sqlalchemy import select

sys.path.insert(0, os.path.dirname(__file__))

from app.db.models.clinical import (
    AppointmentStatus,
    Consultation,
    Diagnosis,
    MedicalRecord,
    NursingCareRecord,
    Prescription,
    Vitals,
)
from app.db.models.system import Notification
from app.db.models.users import PatientProfile, Role, User
from app.services import auth_service, notification_service
from test_phase_d import (  # noqa: F401 - api_env fixture registered here
    COMPLETE_BODY,
    api_env,
    error_code,
    get,
    make_appointment,
    ok,
    post,
)


def _complete(env, appt, **overrides):
    body = {
        **COMPLETE_BODY,
        "prescription_items": [
            {**COMPLETE_BODY["prescription_items"][0], "medicine_id": env.ids["medicine"]}
        ],
        **overrides,
    }
    return post(
        env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}/notes",
        body,
        "doctor",
    )


def _record_vitals(env, **values):
    body = {"patient_id": env.ids["patient"], **values}
    return post(env, "/api/v1/nurse/vitals", body, "nurse")


def test_consultation_captures_duration_advice_and_item_instructions(api_env):
    appt = make_appointment(api_env)
    result = ok(
        _complete(
            api_env,
            appt,
            symptom_duration="4 days",
            prescription_items=[
                {
                    "medicine_id": api_env.ids["medicine"],
                    "dosage": "1 tablet",
                    "frequency": "twice daily",
                    "duration_days": 5,
                    "quantity": 10,
                    "instructions": "After food",
                }
            ],
        )
    )
    assert result["status"] == "complete"

    api_env.db.expire_all()
    consultation = api_env.db.execute(select(Consultation)).scalar_one()
    assert consultation.symptom_duration == "4 days"
    assert consultation.advice == "Rest and hydrate"

    prescription = api_env.db.execute(select(Prescription)).scalar_one()
    assert prescription.items[0].instructions == "After food"


def test_repeated_completion_does_not_create_duplicates(api_env):
    appt = make_appointment(api_env)
    ok(_complete(api_env, appt))

    second = _complete(api_env, appt)
    assert second.status_code == 409

    api_env.db.expire_all()
    assert len(api_env.db.execute(select(Consultation)).scalars().all()) == 1
    assert len(api_env.db.execute(select(MedicalRecord)).scalars().all()) == 1
    assert len(api_env.db.execute(select(Prescription)).scalars().all()) == 1
    assert len(api_env.db.execute(select(Diagnosis)).scalars().all()) == 1


def test_amendment_requires_reason_and_preserves_audit(api_env):
    appt = make_appointment(api_env)
    ok(_complete(api_env, appt))

    no_reason = _complete(api_env, appt, amend=True)
    assert no_reason.status_code == 422
    assert error_code(no_reason) == "AMENDMENT_REASON_REQUIRED"

    amended = _complete(
        api_env,
        appt,
        amend=True,
        amendment_reason="Corrected symptom duration",
        symptom_duration="6 days",
        prescription_items=[],
    )
    assert amended.status_code == 200, amended.text

    api_env.db.expire_all()
    consultation = api_env.db.execute(select(Consultation)).scalar_one()
    assert consultation.symptom_duration == "6 days"
    assert consultation.amendment_reason == "Corrected symptom duration"
    assert consultation.amended_at is not None


def test_doctor_my_patients_lists_treated_patients(api_env):
    make_appointment(api_env, status=AppointmentStatus.CONFIRMED)
    rows = ok(get(api_env, "/api/v1/doctors/me/patients", "doctor"))
    assert len(rows) == 1
    row = rows[0]
    assert row["patient_id"] == api_env.ids["patient"]
    assert row["appointment_count"] >= 1
    assert any(n["id"] == api_env.ids["nurse"] for n in row["nurses"])

    # Other doctors must not inherit the list.
    other = ok(get(api_env, "/api/v1/doctors/me/patients", "doctor2"))
    assert other == []


def test_doctor_vitals_history_range_and_nurse_attribution(api_env):
    created = ok(
        _record_vitals(
            api_env,
            bp_systolic=150,
            bp_diastolic=95,
            temperature_c=38.6,
            heart_rate=110,
            spo2=97,
            blood_sugar=180,
            weight_kg=70,
            confirm_abnormal=True,
        ),
        201,
    )
    assert created["is_abnormal"] is True

    history = ok(get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/vitals", "doctor"))
    assert history["count"] == 1
    reading = history["readings"][0]
    assert reading["nurse_name"]
    assert reading["bp_systolic"] == 150
    assert reading["is_abnormal"] is True

    today = date.today().isoformat()
    ranged = ok(
        get(
            api_env,
            f"/api/v1/doctors/patients/{api_env.ids['patient']}/vitals?from_date={today}&to_date={today}&abnormal_only=true",
            "doctor",
        )
    )
    assert ranged["count"] == 1

    # A doctor with no care relationship cannot read these vitals.
    denied = get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/vitals", "doctor2")
    assert denied.status_code in (403, 404)


def test_nursing_care_record_lifecycle_visible_to_doctor(api_env):
    created = ok(
        post(
            api_env,
            "/api/v1/nurse/care-records",
            {
                "patient_id": api_env.ids["patient"],
                "care_details": "Administered prescribed antibiotics",
                "notes": "No adverse reaction",
            },
            "nurse",
        ),
        201,
    )
    assert created["status"] == "PENDING"

    listed = ok(get(api_env, f"/api/v1/nurse/patients/{api_env.ids['patient']}/care-records", "nurse"))
    assert [r["id"] for r in listed] == [created["id"]]

    completed = ok(post(api_env, f"/api/v1/nurse/care-records/{created['id']}/complete", {}, "nurse"))
    assert completed["status"] == "COMPLETED"
    assert completed["completed_at"]

    # A second completion is rejected, never duplicated.
    assert post(api_env, f"/api/v1/nurse/care-records/{created['id']}/complete", {}, "nurse").status_code == 409

    doctor_view = ok(
        get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/care-records", "doctor")
    )
    assert doctor_view[0]["status"] == "COMPLETED"
    assert doctor_view[0]["nurse_name"]

    api_env.db.expire_all()
    row = api_env.db.get(NursingCareRecord, created["id"])
    assert row.doctor_id == api_env.ids["doctor"]
    assert row.assignment_id is not None


def test_nurse_cannot_create_care_record_for_unassigned_patient(api_env):
    other_user = User(
        public_id="VMH-CW-P2",
        username="patient2cw",
        password_hash="unused",
        full_name="Unassigned Patient",
        role=Role.PATIENT,
        is_active=True,
    )
    api_env.db.add(other_user)
    api_env.db.flush()
    other_patient = PatientProfile(
        user_id=other_user.id, patient_id="VMH-PAT-CW2", gender="Other"
    )
    api_env.db.add(other_patient)
    api_env.db.commit()

    denied = post(
        api_env,
        "/api/v1/nurse/care-records",
        {"patient_id": other_patient.id, "care_details": "Should be blocked"},
        "nurse",
    )
    assert denied.status_code in (403, 404)


def test_patient_medical_history_is_scoped(api_env):
    appt = make_appointment(api_env)
    ok(_complete(api_env, appt))
    ok(_record_vitals(api_env, temperature_c=37.0, heart_rate=72), 201)
    ok(
        post(
            api_env,
            "/api/v1/nurse/care-records",
            {"patient_id": api_env.ids["patient"], "care_details": "Routine observation", "status": "COMPLETED"},
            "nurse",
        ),
        201,
    )

    history = ok(get(api_env, "/api/v1/patients/me/medical-history", "patient"))
    assert history["patient"]["id"] == api_env.ids["patient"]
    assert len(history["consultations"]) == 1
    assert len(history["vitals"]) >= 1
    assert len(history["care_records"]) == 1
    assert any(entry["type"] == "CONSULTATION" for entry in history["timeline"])

    # Another patient (created here) sees only their own empty history.
    other_user = User(
        public_id="VMH-CW-P3",
        username="patient3cw",
        password_hash=auth_service.hash_password("Pass@0703"),
        full_name="Other Patient",
        role=Role.PATIENT,
        is_active=True,
    )
    api_env.db.add(other_user)
    api_env.db.flush()
    api_env.db.add(
        PatientProfile(user_id=other_user.id, patient_id="VMH-PAT-CW3", gender="Other")
    )
    api_env.db.commit()
    token = auth_service.login(api_env.db, "patient3cw", "Pass@0703")["access_token"]
    other = api_env.client.get(
        "/api/v1/patients/me/medical-history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert other.status_code == 200
    assert other.json()["consultations"] == []


def test_vital_thresholds_are_configurable(api_env):
    defaults = ok(get(api_env, "/api/v1/admin/vital-thresholds", "admin"))
    assert defaults["thresholds"]["bp_systolic"]["max"] == 140

    updated = ok(
        api_env.client.put(
            "/api/v1/admin/vital-thresholds",
            headers={"Authorization": f"Bearer {api_env.tokens['admin']}"},
            json={"thresholds": {"bp_systolic": {"max": 130}}},
        )
    )
    assert updated["thresholds"]["bp_systolic"]["max"] == 130
    # Unspecified ranges keep their documented defaults.
    assert updated["thresholds"]["spo2"]["min"] == 94

    from app.core.vital_thresholds import evaluate_values, load_thresholds

    api_env.db.expire_all()
    reasons = evaluate_values({"bp_systolic": 135}, load_thresholds(api_env.db))
    assert any("systolic" in reason for reason in reasons)


def test_notifications_dedupe_same_event(api_env):
    user_id = api_env.db.execute(select(User.id).where(User.username == "doctor1")).scalar_one()
    first = notification_service.notify(
        api_env.db, user_id, "Abnormal vitals", "BP high", category="critical_alert",
        dedupe_key="vitals:999:abnormal",
    )
    second = notification_service.notify(
        api_env.db, user_id, "Abnormal vitals", "BP high", category="critical_alert",
        dedupe_key="vitals:999:abnormal",
    )
    assert first.id == second.id
    count = len(
        api_env.db.execute(
            select(Notification).where(Notification.user_id == user_id)
        ).scalars().all()
    )
    assert count == 1


def test_doctor_patient_history_and_vitals_pdf(api_env):
    ok(_record_vitals(api_env, bp_systolic=120, bp_diastolic=80, heart_rate=70), 201)

    pdf = get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/history/pdf", "doctor")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content.startswith(b"%PDF")

    vitals_pdf = get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/vitals/pdf", "doctor")
    assert vitals_pdf.status_code == 200
    assert vitals_pdf.content.startswith(b"%PDF")

    # Unauthorized doctor is blocked from the PDF too.
    assert get(api_env, f"/api/v1/doctors/patients/{api_env.ids['patient']}/history/pdf", "doctor2").status_code in (403, 404)


def test_consultation_and_medical_history_pdfs(api_env):
    appt = make_appointment(api_env)
    ok(_complete(api_env, appt))
    api_env.db.expire_all()
    consultation = api_env.db.execute(select(Consultation)).scalar_one()

    doctor_pdf = get(
        api_env,
        f"/api/v1/consultation/patients/{api_env.ids['patient']}/consultations/{consultation.id}/pdf",
        "doctor",
    )
    assert doctor_pdf.status_code == 200
    assert doctor_pdf.content.startswith(b"%PDF")

    patient_pdf = get(
        api_env,
        f"/api/v1/patients/me/consultations/{consultation.id}/pdf",
        "patient",
    )
    assert patient_pdf.status_code == 200
    assert patient_pdf.content.startswith(b"%PDF")

    history_pdf = get(api_env, "/api/v1/patients/me/medical-history/pdf", "patient")
    assert history_pdf.status_code == 200
    assert history_pdf.content.startswith(b"%PDF")


def test_nurse_care_report_pdf(api_env):
    ok(
        post(
            api_env,
            "/api/v1/nurse/care-records",
            {"patient_id": api_env.ids["patient"], "care_details": "Pressure area check"},
            "nurse",
        ),
        201,
    )
    pdf = get(api_env, f"/api/v1/nurse/patients/{api_env.ids['patient']}/care-records/pdf", "nurse")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")


def test_duplicate_report_is_read_only(api_env):
    report = ok(get(api_env, "/api/v1/admin/clinical-duplicates", "admin"))
    assert report["read_only"] is True
    assert report["destructive_action_taken"] is False
    assert report["requires_user_approval_for_cleanup"] is True


def test_vitals_edit_preserves_original_values(api_env):
    created = ok(_record_vitals(api_env, temperature_c=37.2, heart_rate=75), 201)
    updated = ok(
        api_env.client.put(
            f"/api/v1/nurse/vitals/{created['id']}",
            headers={"Authorization": f"Bearer {api_env.tokens['nurse']}"},
            json={"patient_id": api_env.ids["patient"], "temperature_c": 37.8, "heart_rate": 88},
        )
    )
    assert updated["temperature_c"] == 37.8
    assert updated["original_values"]
    snapshot = json.loads(updated["original_values"])
    assert snapshot["temperature_c"] == 37.2
    assert snapshot["heart_rate"] == 75
    assert updated["edited_at"]
