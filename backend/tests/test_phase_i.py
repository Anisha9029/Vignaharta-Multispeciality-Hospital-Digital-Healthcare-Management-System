"""Phase I regression tests: analytics filters/scoping and patient vital trends."""
from __future__ import annotations

from datetime import datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Department,
    Diagnosis,
    DoctorSchedule,
    Vitals,
)
from app.db.models.users import (
    AdminProfile,
    DoctorProfile,
    PatientProfile,
    Role,
    User,
)
from app.db.session import get_db
from app.main import app
from app.services import auth_service, scheduling_service

PASSWORD = "Pass@0703"


class Env:
    def __init__(self, client: TestClient, tokens: dict, ids: dict, day):
        self.client = client
        self.tokens = tokens
        self.ids = ids
        self.day = day


@pytest.fixture
def api_env(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'phase_i.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    def add_user(username: str, role: Role, suffix: str) -> User:
        user = User(
            public_id=f"VMH-I-{suffix}",
            username=username,
            password_hash=auth_service.hash_password(PASSWORD),
            full_name=f"Test {username}",
            role=role,
            is_active=True,
            is_demo=True,
        )
        db.add(user)
        db.flush()
        return user

    users = {
        "admin": add_user("admin", Role.ADMIN, "A"),
        "doctor1": add_user("doctor1", Role.DOCTOR, "D1"),
        "doctor2": add_user("doctor2", Role.DOCTOR, "D2"),
        "patient": add_user("patient1", Role.PATIENT, "P"),
    }
    db.add(AdminProfile(user_id=users["admin"].id, admin_id="VMH-A-I"))

    dept_a = Department(name="Cardiology", is_active=True)
    dept_b = Department(name="Dermatology", is_active=True)
    db.add_all([dept_a, dept_b])
    db.flush()

    doctor1 = DoctorProfile(
        user_id=users["doctor1"].id,
        doctor_id="VMH-DOC-I1",
        department_id=dept_a.id,
        specialization="Cardiology",
        experience_years=14,
        photo_url="https://example.invalid/doctor1.png",
        is_available=True,
    )
    doctor2 = DoctorProfile(
        user_id=users["doctor2"].id,
        doctor_id="VMH-DOC-I2",
        department_id=dept_b.id,
        specialization="Dermatology",
        experience_years=9,
        is_available=True,
    )
    patient = PatientProfile(
        user_id=users["patient"].id,
        patient_id="VMH-PAT-I",
        gender="Other",
        blood_group="O+",
    )
    db.add_all([doctor1, doctor2, patient])
    db.flush()

    day = scheduling_service.local_today() + timedelta(days=7)
    db.add(
        DoctorSchedule(
            doctor_id=doctor1.id,
            weekday=day.weekday(),
            shift="MORNING",
            start_time="09:00",
            end_time="12:00",
            slot_minutes=30,
            max_per_slot=1,
            is_active=True,
            valid_from=day,
            valid_until=day + timedelta(days=30),
        )
    )

    past_day = scheduling_service.local_today() - timedelta(days=2)
    past_slot = datetime.combine(past_day, time(9, 0))
    future_slot = datetime.combine(day, time(9, 0))
    slots = [past_slot, past_slot + timedelta(minutes=30), future_slot]
    appointments = [
        Appointment(
            appointment_id=f"APT-I-{i}",
            patient_id=patient.id,
            doctor_id=doctor_id,
            department_id=dept_id,
            slot_start=slots[i],
            status=status,
        )
        for i, (doctor_id, dept_id, status) in enumerate(
            [
                (doctor1.id, dept_a.id, AppointmentStatus.COMPLETED),
                (doctor1.id, dept_a.id, AppointmentStatus.NO_SHOW),
                (doctor2.id, dept_b.id, AppointmentStatus.COMPLETED),
            ]
        )
    ]
    db.add_all(appointments)
    db.flush()

    db.add_all(
        [
            Diagnosis(
                patient_id=patient.id,
                doctor_id=doctor1.id,
                name="Hypertension",
                diagnosed_on=day,
            ),
            Diagnosis(
                patient_id=patient.id,
                doctor_id=doctor2.id,
                name="Acne",
                diagnosed_on=day,
            ),
            Vitals(
                patient_id=patient.id,
                recorded_by=users["admin"].id,
                bp_systolic=120,
                bp_diastolic=80,
                heart_rate=72,
                recorded_at=datetime(2026, 1, 1, 9, 0),
            ),
            Vitals(
                patient_id=patient.id,
                recorded_by=users["admin"].id,
                bp_systolic=132,
                bp_diastolic=86,
                heart_rate=78,
                is_abnormal=True,
                recorded_at=datetime(2026, 2, 1, 9, 0),
            ),
        ]
    )
    db.commit()

    tokens = {
        key: auth_service.login(db, users[key].username, PASSWORD)["access_token"]
        for key in users
    }
    ids = {
        "doctor1": doctor1.id,
        "doctor2": doctor2.id,
        "dept_a": dept_a.id,
        "dept_b": dept_b.id,
    }

    app.dependency_overrides[get_db] = lambda: factory()
    client = TestClient(app)
    yield Env(client, tokens, ids, day)
    app.dependency_overrides.pop(get_db, None)
    db.close()
    engine.dispose()


def headers(env: Env, role: str) -> dict:
    return {"Authorization": f"Bearer {env.tokens[role]}"}


def get(env: Env, path: str, role: str):
    return env.client.get(path, headers=headers(env, role))


def ok(response, status: int = 200):
    assert response.status_code == status, response.text
    return response.json()


def test_admin_sees_all_and_department_filter_applies(api_env):
    env = api_env

    all_load = ok(get(env, "/api/v1/analytics/department-load?days=30", "admin"))
    assert sum(row["count"] for row in all_load) == 3

    filtered = ok(
        get(
            env,
            f"/api/v1/analytics/department-load?days=30&department_id={env.ids['dept_a']}",
            "admin",
        )
    )
    assert [row["department"] for row in filtered] == ["Cardiology"]
    assert sum(row["count"] for row in filtered) == 2

    series = ok(
        get(
            env,
            f"/api/v1/analytics/appointments-timeseries?days=30&department_id={env.ids['dept_b']}",
            "admin",
        )
    )
    assert sum(row["count"] for row in series) == 1


def test_doctor_analytics_are_scoped_to_own_appointments(api_env):
    env = api_env

    diagnoses = ok(get(env, "/api/v1/analytics/top-diagnoses?days=30", "doctor1"))
    assert diagnoses == [{"name": "Hypertension", "count": 1}]

    load = ok(get(env, "/api/v1/analytics/department-load?days=30", "doctor1"))
    assert {row["department"]: row["count"] for row in load} == {"Cardiology": 2}

    no_show = ok(get(env, "/api/v1/analytics/no-show-rate?days=30", "doctor1"))
    assert no_show["total"] == 2
    assert no_show["no_show"] == 1


def test_patient_cannot_read_analytics_or_admin_csv(api_env):
    env = api_env
    assert get(env, "/api/v1/analytics/no-show-rate?days=30", "patient").status_code == 403
    assert get(env, "/api/v1/analytics/appointments/export?days=30", "doctor1").status_code == 403


def test_authenticated_csv_export_honours_department_filter(api_env):
    env = api_env
    response = get(
        env,
        f"/api/v1/analytics/appointments/export?days=30&department_id={env.ids['dept_a']}",
        "admin",
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    body = response.text.strip().splitlines()
    assert len(body) == 3  # header + two Cardiology appointments
    assert "Dermatology" not in response.text


def test_doctor_card_data_and_photo_url_are_exposed(api_env):
    env = api_env

    directory = ok(
        get(
            env,
            f"/api/v1/doctors?day={env.day.isoformat()}&department_id={env.ids['dept_a']}",
            "patient",
        )
    )
    assert len(directory) == 1
    assert directory[0]["doctor_id"] == "VMH-DOC-I1"
    assert directory[0]["photo_url"] == "https://example.invalid/doctor1.png"
    assert directory[0]["specialization"] == "Cardiology"

    appointment_rows = ok(get(env, "/api/v1/appointments/my", "patient"))
    assert appointment_rows
    assert all("doctor_id" in row for row in appointment_rows)
    card_row = next(row for row in appointment_rows if row["doctor_id"] == env.ids["doctor1"])
    assert card_row["doctor_photo_url"] == "https://example.invalid/doctor1.png"


def test_patient_vitals_are_newest_first_and_own_only(api_env):
    env = api_env
    rows = ok(get(env, "/api/v1/patients/me/vitals", "patient"))
    assert [row["bp_systolic"] for row in rows] == [132, 120]
    assert rows[0]["is_abnormal"] is True
