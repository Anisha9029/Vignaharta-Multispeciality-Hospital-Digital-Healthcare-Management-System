"""Phase D regression tests: consultation workflow and appointment authorization."""
from __future__ import annotations

from datetime import datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.ids import new_id
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Consultation,
    ConsultationDiagnosis,
    Department,
    Diagnosis,
    DoctorSchedule,
    MedicalRecord,
    PatientAssignment,
    Prescription,
)
from app.db.models.pharmacy import Medicine, MedicineBatch
from app.db.models.scheduling import PharmacyQueue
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
from app.db.session import get_db
from app.main import app
from app.services import auth_service, scheduling_service

PASSWORD = "Pass@0703"


class Env:
    def __init__(self, client: TestClient, db, tokens: dict, ids: dict, day):
        self.client = client
        self.db = db
        self.tokens = tokens
        self.ids = ids
        self.day = day


@pytest.fixture
def api_env(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'phase_d.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    def add_user(username: str, role: Role, suffix: str) -> User:
        user = User(
            public_id=f"VMH-D-{suffix}",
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
        "doctor": add_user("doctor1", Role.DOCTOR, "D1"),
        "doctor2": add_user("doctor2", Role.DOCTOR, "D2"),
        "nurse": add_user("nurse1", Role.NURSE, "N1"),
        "nurse2": add_user("nurse2", Role.NURSE, "N2"),
        "patient": add_user("patient1", Role.PATIENT, "P"),
        "pharmacist": add_user("pharma1", Role.PHARMACIST, "PH"),
    }
    db.add_all([
        AdminProfile(user_id=users["admin"].id, admin_id="VMH-A-D"),
        PharmacistProfile(user_id=users["pharmacist"].id, pharmacist_id="VMH-PH-D"),
    ])
    department = Department(name="General Medicine", is_active=True)
    db.add(department)
    db.flush()

    doctor = DoctorProfile(
        user_id=users["doctor"].id,
        doctor_id="VMH-DOC-D",
        department_id=department.id,
        specialization="General Medicine",
        experience_years=12,
        is_available=True,
    )
    doctor2 = DoctorProfile(
        user_id=users["doctor2"].id,
        doctor_id="VMH-DOC-D2",
        department_id=department.id,
        specialization="Dermatology",
        experience_years=8,
        is_available=True,
    )
    nurse = NurseProfile(
        user_id=users["nurse"].id, nurse_id="VMH-NUR-D", ward="Ward A", shift="MORNING"
    )
    nurse2 = NurseProfile(
        user_id=users["nurse2"].id, nurse_id="VMH-NUR-D2", ward="Ward B", shift="EVENING"
    )
    patient = PatientProfile(
        user_id=users["patient"].id, patient_id="VMH-PAT-D", gender="Other", blood_group="O+"
    )
    db.add_all([doctor, doctor2, nurse, nurse2, patient])
    db.flush()

    day = scheduling_service.local_today() + timedelta(days=7)
    schedule = DoctorSchedule(
        doctor_id=doctor.id,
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
    db.add(schedule)
    db.add_all([
        PatientAssignment(
            patient_id=patient.id,
            nurse_id=nurse.id,
            doctor_id=doctor.id,
            role="NURSE",
            condition_status="Stable",
            status="Active",
            assignment_date=day,
            start_time="09:00",
            end_time="12:00",
            shift="MORNING",
        ),
        PatientAssignment(
            patient_id=patient.id,
            doctor_id=doctor.id,
            role="DOCTOR",
            condition_status="Stable",
            status="Active",
            assignment_date=day,
        ),
    ])

    medicine = Medicine(
        name="Paracetamol",
        generic_name="Paracetamol",
        purchase_price=5,
        selling_price=10,
        minimum_stock_level=1,
        is_active=True,
    )
    db.add(medicine)
    db.flush()
    db.add(
        MedicineBatch(
            medicine_id=medicine.id,
            batch_no="B-D",
            quantity=20,
            expiry_date=scheduling_service.local_today() + timedelta(days=200),
        )
    )
    db.commit()

    tokens = {
        key: auth_service.login(db, users[key].username, PASSWORD)["access_token"]
        for key in users
    }
    ids = {
        "department": department.id,
        "doctor": doctor.id,
        "doctor2": doctor2.id,
        "nurse": nurse.id,
        "nurse2": nurse2.id,
        "patient": patient.id,
        "medicine": medicine.id,
        "schedule": schedule.id,
    }

    app.dependency_overrides[get_db] = lambda: factory()
    client = TestClient(app)
    yield Env(client, db, tokens, ids, day)
    app.dependency_overrides.pop(get_db, None)
    db.close()
    engine.dispose()


def headers(env: Env, role: str) -> dict:
    return {"Authorization": f"Bearer {env.tokens[role]}"}


def request(env: Env, method: str, path: str, role: str, payload=None):
    return env.client.request(
        method, path, headers=headers(env, role), json=payload if payload is not None else None
    )


def get(env: Env, path: str, role: str):
    return request(env, "GET", path, role)


def post(env: Env, path: str, payload, role: str):
    return request(env, "POST", path, role, payload)


def ok(response, status: int = 200):
    assert response.status_code == status, response.text
    return response.json()


def error_code(response) -> str | None:
    body = response.json()
    return body.get("error", {}).get("code") or body.get("detail", {}).get("code")


def make_appointment(env: Env, status: AppointmentStatus = AppointmentStatus.CONFIRMED) -> Appointment:
    db = env.db
    appt = Appointment(
        appointment_id=new_id(db, "appointment"),
        patient_id=env.ids["patient"],
        doctor_id=env.ids["doctor"],
        department_id=env.ids["department"],
        slot_start=datetime.combine(env.day, time(9, 0)),
        status=status,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt


COMPLETE_BODY = {
    "symptoms": "Fever and cough",
    "observations": "Temp 38.5 C",
    "doctor_notes": "Reviewed history",
    "advice": "Rest and hydrate",
    "complete": True,
    "diagnoses": [{"name": "Viral fever", "notes": "Likely viral"}],
    "prescription_items": [
        {
            "medicine_id": None,  # filled per test from env.ids
            "dosage": "1 tablet",
            "frequency": "twice daily",
            "duration_days": 3,
            "quantity": 2,
        }
    ],
}


def test_complete_consultation_persists_all_linked_records(api_env: Env):
    appt = make_appointment(api_env)
    body = {
        **COMPLETE_BODY,
        "prescription_items": [
            {**COMPLETE_BODY["prescription_items"][0], "medicine_id": api_env.ids["medicine"]}
        ],
    }
    result = ok(post(
        api_env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}/notes",
        body,
        "doctor",
    ))
    assert result["status"] == "complete"
    assert result["prescription_id"]

    api_env.db.expire_all()
    consultations = api_env.db.execute(select(Consultation)).scalars().all()
    assert len(consultations) == 1
    assert consultations[0].appointment_id == appt.appointment_id
    assert api_env.db.execute(select(ConsultationDiagnosis)).scalars().all()
    records = api_env.db.execute(select(MedicalRecord)).scalars().all()
    assert len(records) == 1 and records[0].is_draft is False
    assert api_env.db.execute(select(Diagnosis)).scalars().all()
    prescriptions = api_env.db.execute(select(Prescription)).scalars().all()
    assert len(prescriptions) == 1
    assert api_env.db.execute(select(PharmacyQueue)).scalars().all()
    assert api_env.db.get(Appointment, appt.id).status == AppointmentStatus.COMPLETED
    assert api_env.db.execute(
        select(AuditLog.id).where(AuditLog.action == "CONSULTATION_SAVED")
    ).first() is not None

    viewed = ok(get(
        api_env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}",
        "admin",
    ))
    assert viewed[0]["status"] == "complete"


def test_draft_consultation_does_not_complete_or_prescribe(api_env: Env):
    appt = make_appointment(api_env, AppointmentStatus.PENDING)
    result = ok(post(
        api_env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}/notes",
        {"symptoms": "Headache", "complete": False},
        "doctor",
    ))
    assert result["status"] == "draft"
    assert result["prescription_id"] is None

    api_env.db.expire_all()
    assert api_env.db.get(Appointment, appt.id).status == AppointmentStatus.PENDING
    assert api_env.db.execute(select(Prescription)).scalars().all() == []
    record = api_env.db.execute(select(MedicalRecord)).scalar_one()
    assert record.is_draft is True


def test_completed_consultation_cannot_be_rewritten(api_env: Env):
    appt = make_appointment(api_env)
    body = {
        **COMPLETE_BODY,
        "prescription_items": [
            {**COMPLETE_BODY["prescription_items"][0], "medicine_id": api_env.ids["medicine"]}
        ],
    }
    ok(post(
        api_env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}/notes",
        body,
        "doctor",
    ))
    response = post(
        api_env,
        f"/api/v1/consultation/appointments/{appt.appointment_id}/notes",
        body,
        "doctor",
    )
    assert response.status_code == 409
    assert error_code(response) == "INVALID_STATE"


def test_standalone_prescription_uses_explicit_create_schema(api_env: Env):
    response = post(
        api_env,
        "/api/v1/consultation/prescriptions",
        {
            "patient_id": api_env.ids["patient"],
            "items": [{
                "medicine_id": api_env.ids["medicine"],
                "dosage": "1 tablet",
                "quantity": 1,
            }],
            "notes": "Standalone",
        },
        "doctor",
    )
    result = ok(response, 201)
    assert result["status"] == "ISSUED"

    empty = post(
        api_env,
        "/api/v1/consultation/prescriptions",
        {"patient_id": api_env.ids["patient"], "items": []},
        "doctor",
    )
    assert empty.status_code == 422

    api_env.db.expire_all()
    assert len(api_env.db.execute(select(Prescription)).scalars().all()) == 1


def test_nurse_status_changes_require_assignment(api_env: Env):
    appt = make_appointment(api_env)

    unassigned = post(
        api_env,
        f"/api/v1/appointments/{appt.appointment_id}/status",
        {"status": "CHECKED_IN"},
        "nurse2",
    )
    assert unassigned.status_code == 404

    assigned = post(
        api_env,
        f"/api/v1/appointments/{appt.appointment_id}/status",
        {"status": "CHECKED_IN"},
        "nurse",
    )
    assert ok(assigned)["status"] == "CHECKED_IN"
    api_env.db.expire_all()
    assert api_env.db.get(Appointment, appt.id).status == AppointmentStatus.CHECKED_IN


def test_doctor_detail_exposes_profile_and_schedule(api_env: Env):
    detail = ok(get(api_env, f"/api/v1/doctors/{api_env.ids['doctor']}", "patient"))
    assert detail["experience_years"] == 12
    assert detail["specialization"] == "General Medicine"
    assert detail["schedules"] and detail["schedules"][0]["start_time"] == "09:00"
    missing = get(api_env, "/api/v1/doctors/99999", "patient")
    assert missing.status_code == 404


def test_assign_nurse_endpoint_returns_created_assignment(api_env: Env):
    make_appointment(api_env)
    result = ok(post(
        api_env,
        f"/api/v1/consultation/patients/{api_env.ids['patient']}/assign-nurse",
        {
            "nurse_id": api_env.ids["nurse2"],
            "assignment_date": (api_env.day + timedelta(days=1)).isoformat(),
            "shift": "Evening",
            "notes": "Evening review",
        },
        "doctor",
    ), 201)
    assert result["patient_id"] == api_env.ids["patient"]
    assert result["nurse_id"] == api_env.ids["nurse2"]
    assert result["id"] > 0
    api_env.db.expire_all()
    assignment = api_env.db.get(PatientAssignment, result["id"])
    assert assignment.nurse_id == api_env.ids["nurse2"]
    assert assignment.doctor_id == api_env.ids["doctor"]
