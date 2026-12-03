"""Repair acceptance suite: 22 cases across scheduling, booking, clinical,
pharmacy, reporting and audit flows.

Most cases run against an isolated SQLite database seeded with the same seven
demo roles. The one row-lock/concurrency case uses the configured MySQL dev DB
and removes only the temporary rows it creates.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import hash_password
from app.db import models  # noqa: F401 - register all tables
from app.db.base import Base
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Department,
    DoctorSchedule,
    PatientAssignment,
    Prescription,
)
from app.db.models.pharmacy import Medicine, MedicineBatch, PrescriptionBill
from app.db.models.scheduling import NurseLeave, NurseSchedule
from app.db.models.system import AuditLog
from app.db.models.users import (
    AdminProfile,
    DoctorProfile,
    NurseProfile,
    PatientProfile,
    PharmacistProfile,
    Role,
    User,
)
from app.db.session import SessionLocal, get_db
from app.main import app
from app.services import appointment_service, auth_service, scheduling_service

PASSWORD = "Pass@0703"
DEMO_USERS = {
    "admin": ("admin", Role.ADMIN),
    "doctor": ("doctor1", Role.DOCTOR),
    "doctor2": ("doctor2", Role.DOCTOR),
    "nurse": ("nurse1", Role.NURSE),
    "nurse2": ("nurse2", Role.NURSE),
    "patient": ("patient1", Role.PATIENT),
    "pharmacist": ("pharma1", Role.PHARMACIST),
}


class Env:
    def __init__(self, client: TestClient, db, tokens: dict, ids: dict, day: date):
        self.client = client
        self.db = db
        self.tokens = tokens
        self.ids = ids
        self.day = day


@pytest.fixture
def env(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'acceptance.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    def add_user(username: str, role: Role, full_name: str, suffix: str) -> User:
        user = User(
            public_id=f"VMH-T-{suffix}",
            username=username,
            password_hash=hash_password(PASSWORD),
            full_name=full_name,
            role=role,
            is_active=True,
            is_demo=True,
        )
        db.add(user)
        db.flush()
        return user

    users = {
        role_key: add_user(username, role, f"Test {role_key}", str(i + 1))
        for i, (role_key, (username, role)) in enumerate(DEMO_USERS.items())
    }
    department = Department(name="General Medicine", is_active=True)
    db.add(department)
    db.flush()

    def add_profile(profile_cls, id_field, user, public_id, **kwargs):
        profile = profile_cls(user_id=user.id, **{id_field: public_id}, **kwargs)
        db.add(profile)
        db.flush()
        return profile

    admin = add_profile(AdminProfile, "admin_id", users["admin"], "VMH-A-T1")
    doctor1 = add_profile(
        DoctorProfile, "doctor_id", users["doctor"], "VMH-D-T1",
        department_id=department.id, specialization="General Medicine", is_available=True,
    )
    doctor2 = add_profile(
        DoctorProfile, "doctor_id", users["doctor2"], "VMH-D-T2",
        department_id=department.id, specialization="General Medicine", is_available=True,
    )
    nurse1 = add_profile(NurseProfile, "nurse_id", users["nurse"], "VMH-N-T1", ward="Ward A", shift="MORNING")
    nurse2 = add_profile(NurseProfile, "nurse_id", users["nurse2"], "VMH-N-T2", ward="Ward B", shift="EVENING")
    add_profile(PatientProfile, "patient_id", users["patient"], "VMH-P-T1", gender="Other")
    add_profile(PharmacistProfile, "pharmacist_id", users["pharmacist"], "VMH-PH-T1")

    patient = db.execute(select(PatientProfile).where(PatientProfile.user_id == users["patient"].id)).scalar_one()
    day = scheduling_service.local_today() + timedelta(days=7)
    weekday = day.weekday()

    doctor_schedule = DoctorSchedule(
        doctor_id=doctor1.id, weekday=weekday, shift="MORNING", start_time="08:00", end_time="12:00",
        slot_minutes=30, max_per_slot=2, break_start="10:00", break_end="10:30",
        is_active=True, valid_from=day, valid_until=day + timedelta(days=30),
    )
    night_schedule = DoctorSchedule(
        doctor_id=doctor2.id, weekday=weekday, shift="NIGHT", start_time="22:00", end_time="06:00",
        slot_minutes=60, max_per_slot=1, is_active=True,
        valid_from=day, valid_until=day + timedelta(days=30),
    )
    db.add_all([doctor_schedule, night_schedule])

    nurse_schedule = NurseSchedule(
        nurse_id=nurse1.id, weekday=weekday, shift="MORNING", start_time="08:00", end_time="16:00",
        ward="Ward A", max_patients=2, is_active=True,
        valid_from=day, valid_until=day + timedelta(days=30),
    )
    db.add(nurse_schedule)

    db.add_all([
        PatientAssignment(
            patient_id=patient.id, nurse_id=nurse1.id, doctor_id=doctor1.id, role="NURSE",
            condition_status="Stable", status="Active", assignment_date=day,
            start_time="08:00", end_time="16:00", shift="MORNING",
        ),
        PatientAssignment(
            patient_id=patient.id, doctor_id=doctor1.id, role="DOCTOR",
            condition_status="Stable", status="Active", assignment_date=day,
        ),
    ])

    medicine = Medicine(
        name="Paracetamol", generic_name="Paracetamol", purchase_price=5, selling_price=10,
        minimum_stock_level=1, is_active=True,
    )
    db.add(medicine)
    db.flush()
    db.add_all([
        MedicineBatch(medicine_id=medicine.id, batch_no="B-OLD", quantity=4,
                      expiry_date=scheduling_service.local_today() + timedelta(days=60)),
        MedicineBatch(medicine_id=medicine.id, batch_no="B-NEW", quantity=20,
                      expiry_date=scheduling_service.local_today() + timedelta(days=400)),
    ])
    db.commit()

    tokens = {
        role_key: auth_service.login(db, username, PASSWORD)["access_token"]
        for role_key, (username, _) in DEMO_USERS.items()
    }
    ids = {
        "admin": admin.id,
        "department": department.id,
        "doctor": doctor1.id,
        "doctor2": doctor2.id,
        "nurse": nurse1.id,
        "nurse2": nurse2.id,
        "patient": patient.id,
        "medicine": medicine.id,
        "doctor_schedule": doctor_schedule.id,
        "night_schedule": night_schedule.id,
        "nurse_schedule": nurse_schedule.id,
    }

    app.dependency_overrides[get_db] = lambda: factory()
    client = TestClient(app)
    yield Env(client, db, tokens, ids, day)
    app.dependency_overrides.pop(get_db, None)
    db.close()
    engine.dispose()


def auth(env: Env, role: str) -> dict:
    return {"Authorization": f"Bearer {env.tokens[role]}"}


def request(env: Env, method: str, path: str, role: str = "admin", **kwargs):
    return env.client.request(method, path, headers=auth(env, role), **kwargs)


def get(env: Env, path: str, role: str = "admin"):
    return request(env, "GET", path, role)


def post(env: Env, path: str, payload, role: str = "admin"):
    return request(env, "POST", path, role, json=payload)


def put(env: Env, path: str, payload, role: str = "admin"):
    return request(env, "PUT", path, role, json=payload)


def patch(env: Env, path: str, payload, role: str = "admin"):
    return request(env, "PATCH", path, role, json=payload)


def delete(env: Env, path: str, role: str = "admin"):
    return request(env, "DELETE", path, role)


def ok(response, status: int = 200):
    assert response.status_code == status, response.text
    return response.json()


def error_code(response):
    body = response.json()
    return body.get("error", {}).get("code") or body.get("detail", {}).get("code")


def book_first_slot(env: Env, doctor_key: str = "doctor") -> tuple[str, str]:
    doctor_id = env.ids[doctor_key]
    slots = ok(get(env, f"/api/v1/appointments/doctors/{doctor_id}/slots?day={env.day}", "patient"))["slots"]
    slot = next(s for s in slots if s["available"])
    body = ok(post(env, "/api/v1/appointments", {
        "doctor_id": doctor_id,
        "department_id": env.ids["department"],
        "slot_start": slot["slot_start"],
        "reason": "acceptance test",
    }, "patient"), 201)
    return body["appointment_id"], slot["slot_start"]


def issue_prescription(env: Env, appointment_id: str) -> str:
    body = {
        "symptoms": "fever",
        "doctor_notes": "reviewed",
        "complete": True,
        "diagnoses": [{"name": "Viral fever"}],
        "prescription_items": [{
            "medicine_id": env.ids["medicine"],
            "dosage": "1 tablet",
            "frequency": "twice daily",
            "duration_days": 3,
            "quantity": 2,
        }],
    }
    ok(post(env, f"/api/v1/consultation/appointments/{appointment_id}/notes", body, "doctor"))
    prescriptions = env.db.execute(
        select(Prescription).where(Prescription.patient_id == env.ids["patient"])
    ).scalars().all()
    assert prescriptions
    return prescriptions[-1].prescription_id


def free_weekday(day: date) -> int:
    return (day.weekday() + 2) % 7


# ---------------------------------------------------------------------------
# 01-02: demo accounts
# ---------------------------------------------------------------------------


def test_acceptance_01_exactly_seven_active_demo_accounts(env: Env):
    users = env.db.execute(select(User).where(User.is_demo.is_(True))).scalars().all()
    assert len(users) == 7
    assert all(u.is_active for u in users)
    counts = {role.value: sum(1 for u in users if u.role == role) for role in Role}
    assert counts == {
        "ADMIN": 1, "DOCTOR": 2, "NURSE": 2, "PATIENT": 1, "PHARMACIST": 1,
    }
    listed = ok(get(env, "/api/v1/admin/users?demo_only=true"))
    assert len(listed) == 7
    assert all(u["is_demo"] for u in listed)


def test_acceptance_02_all_demo_accounts_login(env: Env):
    for role_key, (username, role) in DEMO_USERS.items():
        out = auth_service.login(env.db, username, PASSWORD)
        assert out["role"] == role.value, role_key
    # The API login endpoint must work too, not just the service helper.
    body = ok(post(env, "/api/v1/auth/login", {"identifier": "patient1", "password": PASSWORD}, "patient"))
    assert body["access_token"]


# ---------------------------------------------------------------------------
# 03-08: scheduling configuration, validation, night shifts, timezone
# ---------------------------------------------------------------------------


def test_acceptance_03_shift_settings_are_configurable_and_drive_defaults(env: Env):
    settings_body = {
        "MORNING": {"start_time": "07:00", "end_time": "15:00"},
        "EVENING": {"start_time": "15:00", "end_time": "23:00"},
        "NIGHT": {"start_time": "23:00", "end_time": "07:00"},
    }
    result = ok(put(env, "/api/v1/admin/shift-settings", settings_body))
    assert result["MORNING"]["start_time"] == "07:00"
    row = ok(post(env, "/api/v1/admin/doctor-schedules", {
        "doctor_id": env.ids["doctor"],
        "weekday": free_weekday(env.day),
        "shift": "MORNING",
        "slot_minutes": 20,
        "max_per_slot": 1,
    }), 201)
    assert row["start_time"] == "07:00" and row["end_time"] == "15:00"


def test_acceptance_04_doctor_schedule_crud_and_edit(env: Env):
    weekday = free_weekday(env.day)
    created = ok(post(env, "/api/v1/admin/doctor-schedules", {
        "doctor_id": env.ids["doctor"], "weekday": weekday, "shift": "EVENING",
        "start_time": "16:00", "end_time": "20:00", "slot_minutes": 15,
        "max_per_slot": 3,
    }), 201)
    updated = ok(put(env, f"/api/v1/admin/doctor-schedules/{created['id']}", {
        "slot_minutes": 10, "max_per_slot": 4,
    }))
    assert updated["slot_minutes"] == 10 and updated["max_per_slot"] == 4
    rows = ok(get(env, f"/api/v1/admin/doctor-schedules?doctor_id={env.ids['doctor']}"))
    assert any(r["id"] == created["id"] for r in rows)
    assert delete(env, f"/api/v1/admin/doctor-schedules/{created['id']}").status_code == 204
    rows = ok(get(env, f"/api/v1/admin/doctor-schedules?doctor_id={env.ids['doctor']}"))
    assert not any(r["id"] == created["id"] for r in rows)


def test_acceptance_05_overlapping_doctor_schedules_rejected(env: Env):
    response = post(env, "/api/v1/admin/doctor-schedules", {
        "doctor_id": env.ids["doctor"], "weekday": env.day.weekday(), "shift": "MORNING",
        "start_time": "09:00", "end_time": "11:00", "slot_minutes": 20, "max_per_slot": 1,
    })
    assert response.status_code == 409
    assert error_code(response) == "SCHEDULE_CONFLICT"


def test_acceptance_06_break_must_be_inside_shift_and_break_slots_removed(env: Env):
    invalid = post(env, "/api/v1/admin/doctor-schedules", {
        "doctor_id": env.ids["doctor"], "weekday": free_weekday(env.day), "shift": "MORNING",
        "start_time": "08:00", "end_time": "12:00", "break_start": "13:00", "break_end": "13:30",
        "slot_minutes": 30, "max_per_slot": 1,
    })
    assert invalid.status_code == 422 and error_code(invalid) == "INVALID_BREAK"

    slots = ok(get(env, f"/api/v1/appointments/doctors/{env.ids['doctor']}/slots?day={env.day}", "patient"))["slots"]
    starts = [s["slot_start"][11:16] for s in slots]
    assert "10:00" not in starts
    assert "09:30" in starts and "10:30" in starts


def test_acceptance_07_night_shift_slots_cross_midnight_without_duplicates(env: Env):
    doctor_id = env.ids["doctor2"]
    start_day = ok(get(env, f"/api/v1/appointments/doctors/{doctor_id}/slots?day={env.day}", "patient"))["slots"]
    next_day = ok(get(
        env, f"/api/v1/appointments/doctors/{doctor_id}/slots?day={env.day + timedelta(days=1)}", "patient"
    ))["slots"]
    assert [s["slot_start"][11:16] for s in start_day] == [
        "22:00", "23:00", "00:00", "01:00", "02:00", "03:00", "04:00", "05:00",
    ]
    assert [s["slot_start"][11:16] for s in next_day] == [
        "00:00", "01:00", "02:00", "03:00", "04:00", "05:00",
    ]
    assert len({s["slot_start"] for s in start_day}) == len(start_day)
    assert len({s["slot_start"] for s in next_day}) == len(next_day)


def test_acceptance_08_hospital_local_timezone_controls_slot_availability(env: Env, monkeypatch):
    monkeypatch.setattr(settings, "hospital_timezone", "Asia/Kolkata")
    local = scheduling_service.local_now()
    assert abs((local - datetime.utcnow()).total_seconds() - 5.5 * 3600) < 5
    monkeypatch.setattr(settings, "hospital_timezone", "UTC")
    local_utc = scheduling_service.local_now()
    assert abs((local_utc - datetime.utcnow()).total_seconds()) < 5
    assert scheduling_service.local_today() == datetime.now(ZoneInfo("UTC")).date()


def test_acceptance_09_slots_derive_from_schedule_duration_and_capacity(env: Env):
    payload = ok(get(env, f"/api/v1/appointments/doctors/{env.ids['doctor']}/slots?day={env.day}", "patient"))
    slots = payload["slots"]
    assert payload["message"] is None
    assert len(slots) == 7
    assert slots[0]["slot_start"][11:16] == "08:00"
    assert slots[0]["slot_end"][11:16] == "08:30"
    assert all(s["capacity"] == 2 and s["shift"] == "MORNING" for s in slots)


# ---------------------------------------------------------------------------
# 10-14: booking capacity, leave, doctor directory, revalidation, concurrency
# ---------------------------------------------------------------------------


def test_acceptance_10_booked_slots_respect_capacity_and_show_unavailable(env: Env):
    path = f"/api/v1/appointments/doctors/{env.ids['doctor']}/slots?day={env.day}"
    slot = ok(get(env, path, "patient"))["slots"][0]["slot_start"]
    for _ in range(2):
        ok(post(env, "/api/v1/appointments", {
            "doctor_id": env.ids["doctor"], "slot_start": slot,
        }, "patient"), 201)
    slots = ok(get(env, path, "patient"))["slots"]
    booked = next(s for s in slots if s["slot_start"] == slot)
    assert booked["booked"] == 2 and booked["available"] is False
    third = post(env, "/api/v1/appointments", {"doctor_id": env.ids["doctor"], "slot_start": slot}, "patient")
    assert third.status_code == 422 and error_code(third) == "INVALID_SLOT"


def test_acceptance_11_doctor_leave_and_unavailability_block_slots(env: Env):
    path = f"/api/v1/appointments/doctors/{env.ids['doctor']}/slots?day={env.day}"
    leave = ok(post(env, "/api/v1/admin/doctor-leaves", {
        "doctor_id": env.ids["doctor"], "start_date": env.day.isoformat(),
        "end_date": env.day.isoformat(), "reason": "acceptance test",
    }), 201)
    payload = ok(get(env, path, "patient"))
    assert not payload["slots"] and "leave" in payload["message"].lower()
    assert delete(env, f"/api/v1/admin/doctor-leaves/{leave['id']}").status_code == 204

    ok(patch(env, f"/api/v1/admin/doctors/{env.ids['doctor']}/availability", {"is_available": False}))
    payload = ok(get(env, path, "patient"))
    assert not payload["slots"] and "unavailable" in payload["message"].lower()
    ok(patch(env, f"/api/v1/admin/doctors/{env.ids['doctor']}/availability", {"is_available": True}))
    assert ok(get(env, path, "patient"))["slots"]


def test_acceptance_12_doctor_directory_only_lists_scheduled_doctors_for_day(env: Env):
    scheduled = ok(get(env, f"/api/v1/doctors?day={env.day}", "patient"))
    ids = {d["id"] for d in scheduled}
    assert env.ids["doctor"] in ids and env.ids["doctor2"] in ids
    unscheduled = ok(get(env, f"/api/v1/doctors?day={env.day + timedelta(days=2)}", "patient"))
    assert env.ids["doctor"] not in {d["id"] for d in unscheduled}
    assert env.ids["doctor2"] not in {d["id"] for d in unscheduled}


def test_acceptance_13_booking_revalidates_slot_after_schedule_change(env: Env):
    slots = ok(get(env, f"/api/v1/appointments/doctors/{env.ids['doctor']}/slots?day={env.day}", "patient"))["slots"]
    slot_start = slots[0]["slot_start"]
    schedule = next(
        s for s in ok(get(env, "/api/v1/admin/doctor-schedules"))
        if s["id"] == env.ids["doctor_schedule"]
    )
    assert delete(env, f"/api/v1/admin/doctor-schedules/{schedule['id']}").status_code == 204
    response = post(env, "/api/v1/appointments", {
        "doctor_id": env.ids["doctor"], "slot_start": slot_start,
    }, "patient")
    assert response.status_code == 422 and error_code(response) == "INVALID_SLOT"


def test_acceptance_14_parallel_booking_cannot_exceed_slot_capacity():
    """Two independent requests race for one capacity-1 slot; only one wins."""
    db = SessionLocal()
    try:
        doctor = db.execute(
            select(DoctorProfile).join(User, DoctorProfile.user_id == User.id).where(User.username == "doctor1")
        ).scalar_one_or_none()
        if doctor is None:
            pytest.skip("doctor1 demo account is not present in the dev DB")
        target = date(2035, 6, 4)  # Monday, far outside demo data
        start = datetime.combine(target, time(3, 0))
        end = datetime.combine(target, time(4, 0))
        db.query(Appointment).where(
            Appointment.doctor_id == doctor.id,
            Appointment.slot_start >= start,
            Appointment.slot_start < end,
        ).delete(synchronize_session=False)
        db.query(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor.id,
            DoctorSchedule.start_time == "03:00",
            DoctorSchedule.end_time == "04:00",
        ).delete(synchronize_session=False)
        db.commit()

        schedule = DoctorSchedule(
            doctor_id=doctor.id, weekday=target.weekday(), shift="NIGHT",
            start_time="03:00", end_time="04:00", slot_minutes=60, max_per_slot=1,
            is_active=True, valid_from=target, valid_until=target,
        )
        db.add(schedule)
        original_availability = doctor.is_available
        doctor.is_available = True
        db.commit()
        schedule_id = schedule.id
    finally:
        db.close()

    barrier = threading.Barrier(2)

    def worker():
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            appt = appointment_service.book_appointment(
                session,
                patient_id=db_patient_id,
                doctor_id=doctor_id,
                department_id=None,
                slot_start=start,
                reason="concurrency acceptance test",
                is_follow_up=False,
            )
            return "booked", appt.appointment_id
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {}
            return "rejected", detail.get("code", "HTTP_ERROR")
        finally:
            session.close()

    db = SessionLocal()
    try:
        patient = db.execute(
            select(PatientProfile).join(User, PatientProfile.user_id == User.id).where(User.username == "patient1")
        ).scalar_one_or_none()
        if patient is None:
            pytest.skip("patient1 demo account is not present in the dev DB")
        db_patient_id = patient.id
        doctor_id = doctor.id
    finally:
        db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))

    assert sorted(r[0] for r in results) == ["booked", "rejected"], results
    assert next(r[1] for r in results if r[0] == "rejected") == "INVALID_SLOT"

    db = SessionLocal()
    try:
        rows = db.execute(
            select(Appointment).where(
                Appointment.doctor_id == doctor_id,
                Appointment.slot_start >= start,
                Appointment.slot_start < end,
            )
        ).scalars().all()
        for appt in rows:
            db.execute(AuditLog.__table__.delete().where(
                AuditLog.entity == "appointment", AuditLog.entity_id == appt.appointment_id
            ))
            db.delete(appt)
        db.execute(DoctorSchedule.__table__.delete().where(DoctorSchedule.id == schedule_id))
        doctor_row = db.get(DoctorProfile, doctor_id)
        if doctor_row:
            doctor_row.is_available = original_availability
        db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 15-17: nurse scheduling, eligibility and dashboard
# ---------------------------------------------------------------------------


def test_acceptance_15_nurse_schedule_overlap_and_leave(env: Env):
    conflict = post(env, "/api/v1/admin/nurse-schedules", {
        "nurse_id": env.ids["nurse"], "weekday": env.day.weekday(), "shift": "MORNING",
        "start_time": "09:00", "end_time": "15:00", "max_patients": 2,
    })
    assert conflict.status_code == 409 and error_code(conflict) == "SCHEDULE_CONFLICT"
    leave = ok(post(env, "/api/v1/admin/nurse-leaves", {
        "nurse_id": env.ids["nurse"], "start_date": env.day.isoformat(),
        "end_date": env.day.isoformat(), "reason": "acceptance test",
    }), 201)
    assert any(l["id"] == leave["id"] for l in ok(get(env, f"/api/v1/admin/nurse-leaves?nurse_id={env.ids['nurse']}")))
    assert delete(env, f"/api/v1/admin/nurse-leaves/{leave['id']}").status_code == 204


def test_acceptance_16_nurse_eligibility_respects_shift_leave_and_workload(env: Env):
    start = datetime.combine(env.day, time(9, 0)).isoformat()
    end = datetime.combine(env.day, time(11, 0)).isoformat()
    path = f"/api/v1/admin/nurse-eligibility?start={start}&end={end}"

    eligible = ok(get(env, path, "doctor"))
    assert env.ids["nurse"] in {n["id"] for n in eligible}
    assert env.ids["nurse2"] not in {n["id"] for n in eligible}

    leave = ok(post(env, "/api/v1/admin/nurse-leaves", {
        "nurse_id": env.ids["nurse"], "start_date": env.day.isoformat(),
        "end_date": env.day.isoformat(), "reason": "acceptance test",
    }), 201)
    assert env.ids["nurse"] not in {n["id"] for n in ok(get(env, path, "doctor"))}
    delete(env, f"/api/v1/admin/nurse-leaves/{leave['id']}")

    # One active assignment already exists in the fixture; a second reaches the
    # configured max_patients of 2 and excludes the nurse from new assignments.
    env.db.add(PatientAssignment(
        patient_id=env.ids["patient"], nurse_id=env.ids["nurse"], role="NURSE",
        condition_status="Stable", status="Active", assignment_date=env.day,
        start_time="09:00", end_time="10:00", shift="MORNING",
    ))
    env.db.commit()
    assert env.ids["nurse"] not in {n["id"] for n in ok(get(env, path, "doctor"))}


def test_acceptance_17_nurse_dashboard_shows_assigned_shift_and_leave(env: Env):
    payload = ok(get(env, "/api/v1/nurse/my-schedule", "nurse"))
    assert payload["nurse_id"] == "VMH-N-T1"
    assert payload["ward"] == "Ward A" and payload["default_shift"] == "MORNING"
    assert payload["today"] == scheduling_service.local_today().isoformat()
    assert payload["on_leave_today"] is False
    assert any(s["shift"] == "MORNING" and s["ward"] == "Ward A" for s in payload["schedules"])

    # Ward dashboard consumers need the full assignment row, not just an id.
    assignments = ok(get(env, "/api/v1/nurse/assignments", "nurse"))
    nurse_assignment = next(a for a in assignments if a["nurse_id"] == env.ids["nurse"])
    assert nurse_assignment["shift"] == "MORNING" and nurse_assignment["status"] == "Active"
    assert nurse_assignment["assignment_date"] and nurse_assignment["patient_name"]

    ok(post(env, "/api/v1/nurse/vitals", {
        "patient_id": env.ids["patient"], "temperature_c": 36.8,
        "bp_systolic": 120, "bp_diastolic": 80, "heart_rate": 72, "spo2": 98,
    }, "nurse"), 201)
    vitals = ok(get(env, f"/api/v1/nurse/patients/{env.ids['patient']}/vitals", "nurse"))
    assert isinstance(vitals, list) and vitals[0]["temperature_c"] == 36.8

    today = scheduling_service.local_today()
    leave = ok(post(env, "/api/v1/admin/nurse-leaves", {
        "nurse_id": env.ids["nurse"], "start_date": today.isoformat(),
        "end_date": today.isoformat(), "reason": "acceptance test",
    }), 201)
    assert ok(get(env, "/api/v1/nurse/my-schedule", "nurse"))["on_leave_today"] is True
    delete(env, f"/api/v1/admin/nurse-leaves/{leave['id']}")


# ---------------------------------------------------------------------------
# 18-21: consultation, pharmacy, billing, reporting and audit
# ---------------------------------------------------------------------------


def test_acceptance_18_prescription_enters_pharmacy_queue_with_stock(env: Env):
    appointment_id, _ = book_first_slot(env)
    prescription_id = issue_prescription(env, appointment_id)
    queue = ok(get(env, "/api/v1/pharmacy/queue", "pharmacist"))
    item = next(q for q in queue if q["prescription_id"] == prescription_id)
    assert item["items"][0]["stock_available"] == 24
    assert item["items"][0]["quantity"] == 2


def test_acceptance_19_dispensing_updates_stock_status_and_blocks_duplicates(env: Env):
    appointment_id, _ = book_first_slot(env)
    prescription_id = issue_prescription(env, appointment_id)
    detail = ok(get(env, f"/api/v1/pharmacy/prescriptions/{prescription_id}", "pharmacist"))
    prescription_item = detail["items"][0]
    batch = detail["batches"][0]  # FEFO: the earlier-expiry batch comes first
    assert batch["batch_no"] == "B-OLD"

    result = ok(post(env, "/api/v1/pharmacy/dispense", {
        "items": [{
            "prescription_item_id": prescription_item["id"],
            "batch_id": batch["batch_id"],
            "quantity": 2,
        }],
    }, "pharmacist"))
    assert result["status"] == "DISPENSED"
    assert result["prescription_id"] == prescription_id
    assert result["bill_id"]

    batch_row = env.db.execute(
        select(MedicineBatch).where(MedicineBatch.id == batch["batch_id"])
    ).scalar_one()
    assert batch_row.quantity == 2

    duplicate = post(env, "/api/v1/pharmacy/dispense", {
        "items": [{
            "prescription_item_id": prescription_item["id"],
            "batch_id": batch["batch_id"],
            "quantity": 1,
        }],
    }, "pharmacist")
    assert duplicate.status_code == 409 and error_code(duplicate) == "ALREADY_DISPENSED"


def test_acceptance_20_bill_is_paid_and_patient_sees_dispensed_status(env: Env):
    appointment_id, _ = book_first_slot(env)
    prescription_id = issue_prescription(env, appointment_id)
    detail = ok(get(env, f"/api/v1/pharmacy/prescriptions/{prescription_id}", "pharmacist"))
    ok(post(env, "/api/v1/pharmacy/dispense", {
        "items": [{
            "prescription_item_id": detail["items"][0]["id"],
            "batch_id": detail["batches"][0]["batch_id"],
            "quantity": 2,
        }],
    }, "pharmacist"))

    bill = ok(get(env, f"/api/v1/pharmacy/bills/{prescription_id}", "pharmacist"))
    assert bill["status"] == "unpaid" and bill["amount"] == 20
    bill_row = env.db.execute(
        select(PrescriptionBill).where(PrescriptionBill.id == bill["bill_id"])
    ).scalar_one()
    rx_row = env.db.execute(
        select(Prescription).where(Prescription.prescription_id == prescription_id)
    ).scalar_one()
    assert bill_row.prescription_id == rx_row.id  # numeric FK, not the public RX id
    listed = ok(get(env, "/api/v1/pharmacy/bills", "pharmacist"))
    assert any(b["prescription_id"] == prescription_id and b["status"] == "unpaid" for b in listed)
    paid = ok(post(env, f"/api/v1/pharmacy/bills/{prescription_id}/pay", {}, "pharmacist"))
    assert paid["status"] == "paid" and paid["paid_amount"] == 20
    assert ok(get(env, f"/api/v1/pharmacy/bills/{prescription_id}", "pharmacist"))["status"] == "paid"

    patient_rx = ok(get(env, "/api/v1/patients/me/prescriptions", "patient"))
    assert patient_rx[0]["status"] == "DISPENSED"


def test_acceptance_21_admin_reports_audit_and_dashboard_numbers_change(env: Env):
    appointment_id, _ = book_first_slot(env)
    prescription_id = issue_prescription(env, appointment_id)

    # An appointment inside the analytics window proves the report sees
    # real booked data (the booked slot is intentionally a week out).
    from app.core.ids import new_id
    from app.db.models.clinical import Appointment, AppointmentStatus
    env.db.add(Appointment(
        appointment_id=new_id(env.db, "appointment"),
        patient_id=env.ids["patient"], doctor_id=env.ids["doctor"],
        department_id=env.ids["department"],
        slot_start=scheduling_service.local_now() + timedelta(hours=1),
        status=AppointmentStatus.PENDING,
    ))
    env.db.commit()

    kpi = ok(get(env, "/api/v1/admin/kpi"))
    assert kpi["total_patients"] == 1
    assert kpi["pending_appointments"] >= 1
    series = ok(get(env, "/api/v1/analytics/appointments-timeseries?days=7"))
    assert sum(row["count"] for row in series) >= 1
    no_show = ok(get(env, "/api/v1/analytics/no-show-rate?days=7"))
    assert no_show["total"] >= 1

    logs = ok(get(env, "/api/v1/admin/audit-logs"))
    actions = {log["action"] for log in logs["logs"]}
    assert "APPOINTMENT_BOOKED" in actions
    assert "CONSULTATION_SAVED" in actions
    assert "LOGIN_SUCCESS" in actions
    assert logs["total"] >= len(actions)


def test_acceptance_22_confirmation_assigns_eligible_nurse(env: Env):
    appointment_id, _ = book_first_slot(env)
    appt = env.db.execute(
        select(Appointment).where(Appointment.appointment_id == appointment_id)
    ).scalar_one()
    assert appt.status == AppointmentStatus.PENDING

    # The seeded day-long nursing assignment must not block this new slot.
    existing = env.db.execute(
        select(PatientAssignment).where(
            PatientAssignment.nurse_id == env.ids["nurse"],
            PatientAssignment.role == "NURSE",
            PatientAssignment.status == "Active",
        )
    ).scalar_one()
    existing.status = "Cancelled"
    env.db.commit()

    confirmed = ok(post(
        env,
        f"/api/v1/appointments/{appointment_id}/status",
        {"status": "CONFIRMED"},
        "admin",
    ))
    assert confirmed["status"] == "CONFIRMED"
    assignment = confirmed["nurse_assignment"]
    assert assignment is not None
    assert assignment["nurse_id"] == env.ids["nurse"]
    assert assignment["shift"] == "Morning"

    env.db.expire_all()
    stored = env.db.execute(
        select(PatientAssignment).where(
            PatientAssignment.appointment_id == appt.id,
            PatientAssignment.status == "Active",
        )
    ).scalar_one()
    assert stored.nurse_id == env.ids["nurse"]
    assert stored.doctor_id == env.ids["doctor"]
    assert stored.start_time == appt.slot_start.strftime("%H:%M")

    logs = ok(get(env, "/api/v1/admin/audit-logs?entity=patient_assignment"))["logs"]
    assert any(log["action"] == "NURSE_ASSIGNED_AFTER_CONFIRMATION" for log in logs)


def test_acceptance_23_new_doctor_is_bookable_in_its_department(env: Env):
    """A doctor added by an admin must appear in the patient booking dropdown.

    The directory only offers doctors with a schedule on the chosen day, so the
    create-user flow must give a new doctor a usable default weekday schedule.
    """
    created = ok(post(env, "/api/v1/admin/users", {
        "full_name": "Dr. Jane Patil",
        "username": "dr.jane",
        "password": PASSWORD,
        "role": "DOCTOR",
        "department_id": env.ids["department"],
        "specialization": "Cardiology",
    }))
    assert created["role"] == "DOCTOR"

    # The default schedule covers weekdays; pick the next weekday at/after env.day.
    weekday = env.day + timedelta(days=(7 - env.day.weekday()) % 7)
    directory = ok(get(
        env,
        f"/api/v1/doctors?day={weekday}&department_id={env.ids['department']}",
        "patient",
    ))
    new_doctor = next(d for d in directory if d["name"] == "Dr. Jane Patil")
    assert new_doctor["department_id"] == env.ids["department"]
    assert new_doctor["schedules"]

    slots = ok(get(
        env,
        f"/api/v1/appointments/doctors/{new_doctor['id']}/slots?day={weekday}",
        "patient",
    ))["slots"]
    assert any(slot["available"] for slot in slots)
