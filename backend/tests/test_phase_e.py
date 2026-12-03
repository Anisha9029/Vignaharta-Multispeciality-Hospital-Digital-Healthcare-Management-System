"""Phase E regression tests: nurse role gates, notes and vitals ordering."""
from __future__ import annotations

import os
import sys
from datetime import timedelta

from sqlalchemy import select

sys.path.insert(0, os.path.dirname(__file__))

from app.db.models.clinical import NursingNote, PatientAssignment, Vitals
from app.db.models.users import PatientProfile, Role, User
from app.services import scheduling_service
from test_phase_d import api_env, get, ok, post  # noqa: F401 - imported fixture is registered here


def _nurse_user_id(env):
    return env.db.execute(select(User.id).where(User.username == "nurse1")).scalar_one()


def test_note_creation_and_history_require_assignment(api_env):
    created = ok(post(
        api_env,
        f"/api/v1/nurse/patients/{api_env.ids['patient']}/notes",
        {"note": "Patient comfortable, no complaints."},
        "nurse",
    ), 201)
    assert created["status"] == "ok"

    history = ok(get(
        api_env,
        f"/api/v1/nurse/patients/{api_env.ids['patient']}/notes",
        "nurse",
    ))
    assert len(history) == 1
    assert history[0]["note"] == "Patient comfortable, no complaints."

    api_env.db.expire_all()
    note = api_env.db.get(NursingNote, created["id"])
    assert note.nurse_id == api_env.ids["nurse"]
    assert note.patient_id == api_env.ids["patient"]

    empty = post(
        api_env,
        f"/api/v1/nurse/patients/{api_env.ids['patient']}/notes",
        {"note": "   "},
        "nurse",
    )
    assert empty.status_code == 422

    other_user = User(
        public_id="VMH-E-P2",
        username="patient2",
        password_hash="unused",
        full_name="Unassigned Patient",
        role=Role.PATIENT,
        is_active=True,
    )
    api_env.db.add(other_user)
    api_env.db.flush()
    other_patient = PatientProfile(
        user_id=other_user.id, patient_id="VMH-PAT-E2", gender="Other"
    )
    api_env.db.add(other_patient)
    api_env.db.commit()

    denied = post(
        api_env,
        f"/api/v1/nurse/patients/{other_patient.id}/notes",
        {"note": "Should be blocked."},
        "nurse",
    )
    assert denied.status_code in (403, 404)


def test_nurse_endpoints_reject_non_nurses(api_env):
    patient_path = f"/api/v1/nurse/patients/{api_env.ids['patient']}"
    assert get(api_env, "/api/v1/nurse/assignments", "doctor").status_code == 403
    assert get(api_env, f"{patient_path}/vitals", "patient").status_code == 403
    assert get(api_env, f"{patient_path}/notes", "admin").status_code == 403
    assert post(
        api_env,
        "/api/v1/nurse/vitals",
        {"patient_id": api_env.ids["patient"], "heart_rate": 72},
        "doctor",
    ).status_code == 403
    assert post(
        api_env,
        f"{patient_path}/notes",
        {"note": "Not a nurse."},
        "patient",
    ).status_code == 403


def test_vitals_history_orders_by_recorded_time_not_insert_time(api_env):
    db = api_env.db
    now = scheduling_service.local_now()
    nurse_user_id = _nurse_user_id(api_env)
    assignment = db.execute(
        select(PatientAssignment).where(
            PatientAssignment.patient_id == api_env.ids["patient"],
            PatientAssignment.nurse_id == api_env.ids["nurse"],
        )
    ).scalar_one()

    older_reading = Vitals(
        patient_id=api_env.ids["patient"],
        recorded_by=nurse_user_id,
        assignment_id=assignment.id,
        recorded_at=now - timedelta(days=2),
        created_at=now,
        heart_rate=70,
    )
    newer_reading = Vitals(
        patient_id=api_env.ids["patient"],
        recorded_by=nurse_user_id,
        assignment_id=assignment.id,
        recorded_at=now - timedelta(days=1),
        created_at=now - timedelta(days=10),
        heart_rate=88,
    )
    db.add_all([older_reading, newer_reading])
    db.commit()

    rows = ok(get(
        api_env,
        f"/api/v1/nurse/patients/{api_env.ids['patient']}/vitals",
        "nurse",
    ))
    assert [row["heart_rate"] for row in rows] == [88, 70]
