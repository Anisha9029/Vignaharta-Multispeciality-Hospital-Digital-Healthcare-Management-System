"""Phase C regression tests: leave lifecycle, holidays and overnight overlap."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.clinical import DoctorLeave, DoctorSchedule
from app.db.models.scheduling import NurseLeave
from app.db.models.system import Holiday
from app.db.models.users import DoctorProfile, NurseProfile, PatientProfile, Role, User
from app.db.session import get_db
from app.main import app
from app.services import appointment_service, auth_service, scheduling_service

PASSWORD = "Pass@0703"


@pytest.fixture
def staff_db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool, future=True
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    doctor_user = User(
        public_id="T-DOC", username="doctor1", password_hash=auth_service.hash_password(PASSWORD),
        full_name="Test Doctor", role=Role.DOCTOR, is_active=True,
    )
    nurse_user = User(
        public_id="T-NUR", username="nurse1", password_hash=auth_service.hash_password(PASSWORD),
        full_name="Test Nurse", role=Role.NURSE, is_active=True,
    )
    db.add_all([doctor_user, nurse_user])
    db.flush()
    doctor = DoctorProfile(user_id=doctor_user.id, doctor_id="DOC-0001")
    nurse = NurseProfile(user_id=nurse_user.id, nurse_id="NUR-0001")
    db.add_all([doctor, nurse])
    db.commit()
    try:
        yield db, doctor, nurse
    finally:
        db.close()
        engine.dispose()


def test_leave_can_be_edited_and_deactivated(staff_db):
    db, doctor, _ = staff_db
    created = scheduling_service.save_doctor_leave(
        db,
        {
            "doctor_id": doctor.id,
            "start_date": "2026-12-10",
            "end_date": "2026-12-12",
            "reason": "Conference",
        },
    )
    assert created["is_active"] is True
    updated = scheduling_service.save_doctor_leave(
        db,
        {"is_active": False, "reason": "Cancelled conference", "end_date": "2026-12-11"},
        created["id"],
    )
    assert updated["is_active"] is False
    assert updated["end_date"] == "2026-12-11"
    assert db.get(DoctorLeave, created["id"]) is not None
    assert scheduling_service.list_doctor_leaves(db, doctor.id, active_only=True) == []


def test_inactive_leave_does_not_block_slots(staff_db):
    db, doctor, _ = staff_db
    day = date.today() + timedelta(days=7)
    scheduling_service.save_doctor_schedule(
        db,
        {
            "doctor_id": doctor.id,
            "weekday": day.weekday(),
            "shift": "MORNING",
            "start_time": "09:00",
            "end_time": "11:00",
            "slot_minutes": 30,
        },
    )
    leave = scheduling_service.save_doctor_leave(
        db,
        {
            "doctor_id": doctor.id,
            "start_date": day.isoformat(),
            "end_date": day.isoformat(),
            "reason": "Personal",
        },
    )
    assert appointment_service.generate_slots(db, doctor.id, day)["slots"] == []
    scheduling_service.save_doctor_leave(db, {"is_active": False}, leave["id"])
    assert appointment_service.generate_slots(db, doctor.id, day)["slots"]


def test_holiday_blocks_slots(staff_db):
    db, doctor, _ = staff_db
    day = date.today() + timedelta(days=10)
    scheduling_service.save_doctor_schedule(
        db,
        {
            "doctor_id": doctor.id,
            "weekday": day.weekday(),
            "shift": "MORNING",
            "start_time": "09:00",
            "end_time": "11:00",
            "slot_minutes": 30,
        },
    )
    assert appointment_service.generate_slots(db, doctor.id, day)["slots"]
    scheduling_service.save_holiday(
        db, {"name": "Hospital Foundation Day", "holiday_date": day.isoformat()}
    )
    blocked = appointment_service.generate_slots(db, doctor.id, day)
    assert blocked["slots"] == []
    assert "closed" in blocked["message"].lower()


def test_overnight_schedule_overlap_is_rejected(staff_db):
    db, doctor, _ = staff_db
    monday = (date.today() + timedelta(days=14)).weekday()
    tuesday = (date.today() + timedelta(days=15)).weekday()
    scheduling_service.save_doctor_schedule(
        db,
        {
            "doctor_id": doctor.id,
            "weekday": monday,
            "shift": "NIGHT",
            "start_time": "22:00",
            "end_time": "06:00",
            "slot_minutes": 30,
        },
    )
    with pytest.raises(HTTPException) as exc:
        scheduling_service.save_doctor_schedule(
            db,
            {
                "doctor_id": doctor.id,
                "weekday": tuesday,
                "shift": "MORNING",
                "start_time": "02:00",
                "end_time": "10:00",
                "slot_minutes": 30,
            },
        )
    assert exc.value.status_code == 409
    assert db.execute(select(DoctorSchedule)).scalars().all().__len__() == 1


def test_nurse_leave_can_be_edited(staff_db):
    db, _, nurse = staff_db
    created = scheduling_service.save_nurse_leave(
        db,
        {"nurse_id": nurse.id, "start_date": "2026-12-15", "end_date": "2026-12-16", "reason": "Leave"},
    )
    updated = scheduling_service.save_nurse_leave(
        db, {"reason": "Approved leave", "is_active": False}, created["id"]
    )
    assert updated["reason"] == "Approved leave"
    assert updated["is_active"] is False
    assert db.get(NurseLeave, created["id"]) is not None


def test_staff_schedule_endpoint_is_scoped_and_role_gated():
    """Doctors/nurses see only their own leave plus holidays; patients are blocked."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool, future=True
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    users = {}
    for username, role, suffix in (
        ("doctor.c", Role.DOCTOR, "D"),
        ("doctor.other.c", Role.DOCTOR, "D2"),
        ("nurse.c", Role.NURSE, "N"),
        ("patient.c", Role.PATIENT, "P"),
    ):
        users[username] = User(
            public_id=f"VMH-C-{suffix}",
            username=username,
            password_hash=auth_service.hash_password(PASSWORD),
            full_name=f"Test {username}",
            role=role,
            is_active=True,
            is_demo=True,
        )
    db.add_all(list(users.values()))
    db.flush()

    doctor = DoctorProfile(user_id=users["doctor.c"].id, doctor_id="DOC-C-1")
    other = DoctorProfile(user_id=users["doctor.other.c"].id, doctor_id="DOC-C-2")
    nurse = NurseProfile(user_id=users["nurse.c"].id, nurse_id="NUR-C-1")
    db.add_all([
        doctor,
        other,
        nurse,
        PatientProfile(user_id=users["patient.c"].id, patient_id="VMH-PAT-C"),
    ])
    db.flush()

    scheduling_service.save_doctor_leave(
        db, {"doctor_id": doctor.id, "start_date": "2026-12-20", "end_date": "2026-12-21", "reason": "Mine"}
    )
    scheduling_service.save_doctor_leave(
        db, {"doctor_id": other.id, "start_date": "2026-12-22", "end_date": "2026-12-23", "reason": "Other"}
    )
    scheduling_service.save_nurse_leave(
        db, {"nurse_id": nurse.id, "start_date": "2026-12-24", "end_date": "2026-12-24", "reason": "Nurse leave"}
    )
    scheduling_service.save_holiday(
        db, {"name": "Founders Day", "holiday_date": "2026-12-25"}
    )
    db.commit()

    tokens = {
        username: auth_service.login(db, username, PASSWORD)["access_token"]
        for username in users
    }
    app.dependency_overrides[get_db] = lambda: factory()
    client = TestClient(app)
    try:
        doctor_response = client.get(
            "/api/v1/staff/my-schedule",
            headers={"Authorization": f"Bearer {tokens['doctor.c']}"},
        )
        assert doctor_response.status_code == 200
        doctor_body = doctor_response.json()
        assert doctor_body["staff_id"] == "DOC-C-1"
        assert [leave["reason"] for leave in doctor_body["leaves"]] == ["Mine"]
        assert doctor_body["holidays"][0]["name"] == "Founders Day"

        nurse_response = client.get(
            "/api/v1/staff/my-schedule",
            headers={"Authorization": f"Bearer {tokens['nurse.c']}"},
        )
        assert nurse_response.status_code == 200
        nurse_body = nurse_response.json()
        assert nurse_body["staff_id"] == "NUR-C-1"
        assert [leave["reason"] for leave in nurse_body["leaves"]] == ["Nurse leave"]

        patient_response = client.get(
            "/api/v1/staff/my-schedule",
            headers={"Authorization": f"Bearer {tokens['patient.c']}"},
        )
        assert patient_response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()
        engine.dispose()
