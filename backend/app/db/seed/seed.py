"""Reliable idempotent demo seed.

Run with ``python -m app.db.seed`` or via START_HERE.bat. The seed only creates
missing rows and backfills links; it never resets, drops or rewrites existing
medical data. Exactly seven accounts are marked as demo accounts.
"""
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.ids import new_id
from app.core.security import hash_password
from app.db.models.clinical import (
    Appointment,
    Department,
    DoctorSchedule,
    PatientAssignment,
    Prescription,
)
from app.db.models.pharmacy import Medicine, MedicineBatch
from app.db.models.scheduling import NurseSchedule, PharmacyQueue
from app.db.models.system import Notification, SystemSetting
from app.db.models.users import (
    AdminProfile,
    DoctorProfile,
    NurseProfile,
    PatientProfile,
    PharmacistProfile,
    Role,
    User,
)
from app.db.session import SessionLocal, init_db
from app.services import pharmacy_service, scheduling_service

DEMO_PASSWORD = "Pass@0703"

DEPARTMENTS = [
    ("Cardiology", "Heart and cardiovascular care"),
    ("Orthopedics", "Bones, joints and sports injuries"),
    ("Pediatrics", "Child and infant care"),
    ("Dermatology", "Skin, hair and nail care"),
    ("General Medicine", "General outpatient care"),
    ("ENT", "Ear, nose and throat care"),
]

# Exactly seven demo accounts: 1 admin, 2 doctors, 2 nurses, 1 patient, 1 pharmacist.
DEMO_USERS = [
    {"username": "admin", "full_name": "Admin", "role": Role.ADMIN, "email": "admin@vmh.local"},
    {"username": "doctor1", "full_name": "DR1", "role": Role.DOCTOR, "email": "doctor1@vmh.local"},
    {"username": "doctor2", "full_name": "DR2", "role": Role.DOCTOR, "email": "doctor2@vmh.local"},
    {"username": "nurse1", "full_name": "Nurse", "role": Role.NURSE, "email": "nurse1@vmh.local"},
    {"username": "nurse2", "full_name": "Nurse2", "role": Role.NURSE, "email": "nurse2@vmh.local"},
    {"username": "patient1", "full_name": "Patient 1", "role": Role.PATIENT, "email": "patient1@vmh.local"},
    {"username": "pharma1", "full_name": "Pharma", "role": Role.PHARMACIST, "email": "pharma1@vmh.local"},
]
DEMO_USERNAMES = [u["username"] for u in DEMO_USERS]

MEDICINES = [
    ("Amoxicillin 500mg", "Amoxicillin", "Antibiotic", 6.0, 12.0, 30),
    ("Paracetamol 650mg", "Paracetamol", "Analgesic", 2.0, 5.0, 50),
    ("Atorvastatin 10mg", "Atorvastatin", "Cardio", 9.0, 18.0, 25),
    ("Metformin 500mg", "Metformin", "Diabetes", 4.0, 9.0, 20),
    ("Cetirizine 10mg", "Cetirizine", "Antihistamine", 3.0, 7.0, 15),
    ("Omeprazole 20mg", "Omeprazole", "Gastro", 5.0, 11.0, 18),
    ("Ibuprofen 400mg", "Ibuprofen", "Analgesic", 4.0, 8.0, 22),
    ("Azithromycin 500mg", "Azithromycin", "Antibiotic", 12.0, 24.0, 10),
]


def _user(db: Session, username: str) -> User | None:
    return db.execute(select(User).where(User.username == username)).scalar_one_or_none()


def _profile(db: Session, model, user_id: int):
    return db.execute(select(model).where(model.user_id == user_id)).scalar_one_or_none()


def _ensure_user(db: Session, spec: dict) -> User:
    user = _user(db, spec["username"])
    created = user is None
    if created:
        user = User(
            public_id=new_id(db, "user"),
            username=spec["username"],
            full_name=spec["full_name"],
            role=spec["role"],
            email=spec["email"],
            password_hash=hash_password(DEMO_PASSWORD),
            is_active=True,
        )
        db.add(user)
        db.flush()
    # Demo flag is maintained by the seed; account activation is explicit.
    user.is_demo = True
    if created:
        profile_for = {
            Role.ADMIN: lambda: AdminProfile(user_id=user.id, admin_id=new_id(db, "admin")),
            Role.DOCTOR: lambda: DoctorProfile(user_id=user.id, doctor_id=new_id(db, "doctor"), is_available=True),
            Role.NURSE: lambda: NurseProfile(user_id=user.id, nurse_id=new_id(db, "nurse")),
            Role.PATIENT: lambda: PatientProfile(user_id=user.id, patient_id=new_id(db, "patient")),
            Role.PHARMACIST: lambda: PharmacistProfile(user_id=user.id, pharmacist_id=new_id(db, "pharmacist")),
        }
        db.add(profile_for[spec["role"]]())
    return user


def _ensure_departments(db: Session) -> dict[str, Department]:
    rows = {}
    for name, description in DEPARTMENTS:
        dept = db.execute(select(Department).where(Department.name == name)).scalar_one_or_none()
        if dept is None:
            dept = Department(name=name, description=description)
            db.add(dept)
            db.flush()
        rows[name] = dept
    return rows


def _ensure_medicines(db: Session) -> None:
    if db.execute(select(Medicine.id).limit(1)).first():
        return
    for name, generic, category, cost, price, minimum in MEDICINES:
        med = Medicine(
            name=name, generic_name=generic, category=category,
            manufacturer="Vighnaharta Remedies", supplier="MediSupply Co",
            purchase_price=cost, selling_price=price, minimum_stock_level=minimum,
        )
        db.add(med)
        db.flush()
        db.add_all([
            MedicineBatch(medicine_id=med.id, batch_no=f"BATCH-{med.id}A", quantity=minimum + 40,
                          expiry_date=date.today() + timedelta(days=420)),
            MedicineBatch(medicine_id=med.id, batch_no=f"BATCH-{med.id}B", quantity=minimum,
                          expiry_date=date.today() + timedelta(days=75)),
        ])
    db.flush()


def _ensure_settings(db: Session) -> None:
    defaults = [
        ("hospital_name", settings.app_name, "general"),
        ("appointment_slot_minutes", "20", "scheduling"),
        ("emergency_number", "112", "general"),
        ("visiting_hours", "4:00 PM - 7:00 PM", "general"),
        ("chatbot_enabled", "true", "chatbot"),
    ]
    for shift, (start, end) in scheduling_service.SHIFT_DEFAULTS.items():
        defaults.append((f"shift.{shift.lower()}.start", start, "shifts"))
        defaults.append((f"shift.{shift.lower()}.end", end, "shifts"))
    for key, value, group in defaults:
        row = db.execute(select(SystemSetting).where(SystemSetting.key == key)).scalar_one_or_none()
        if row is None:
            db.add(SystemSetting(key=key, value=value, group=group))
    db.flush()


def _ensure_staff_schedules(db: Session) -> None:
    today = scheduling_service.local_today()
    for username in ("doctor1", "doctor2"):
        user = _user(db, username)
        doctor = _profile(db, DoctorProfile, user.id) if user else None
        if doctor is None:
            continue
        existing = db.execute(
            select(DoctorSchedule.id).where(DoctorSchedule.doctor_id == doctor.id)
        ).first()
        if existing:
            continue  # admin-configured schedules are never overwritten
        for weekday in range(5):
            db.add(DoctorSchedule(
                doctor_id=doctor.id, weekday=weekday, shift="MORNING",
                start_time="06:00", end_time="14:00", break_start="13:00", break_end="13:30",
                slot_minutes=20, max_per_slot=2, is_active=True,
                valid_from=today - timedelta(days=30), valid_until=None,
            ))
    # Backfill doctors added by an administrator before default schedules were
    # created at user-creation time. Doctors with any schedule are left alone.
    start, end = scheduling_service.shift_bounds(db, "MORNING")
    all_doctors = db.execute(
        select(DoctorProfile)
        .join(User, DoctorProfile.user_id == User.id)
        .where(User.is_active.is_(True))
    ).scalars().all()
    for doctor in all_doctors:
        existing = db.execute(
            select(DoctorSchedule.id).where(DoctorSchedule.doctor_id == doctor.id)
        ).first()
        if existing:
            continue
        for weekday in range(5):
            db.add(DoctorSchedule(
                doctor_id=doctor.id, weekday=weekday, shift="MORNING",
                start_time=start, end_time=end,
                slot_minutes=20, max_per_slot=2, is_active=True,
                valid_from=today, valid_until=None,
            ))
    for username, shift, ward in (("nurse1", "MORNING", "ICU"), ("nurse2", "EVENING", "General Ward")):
        user = _user(db, username)
        nurse = _profile(db, NurseProfile, user.id) if user else None
        if nurse is None:
            continue
        # Keep the profile's displayed ward/shift in sync with its roster,
        # but never overwrite values an administrator set explicitly.
        if nurse.shift is None:
            nurse.shift = shift
        if nurse.ward is None:
            nurse.ward = ward
        existing = db.execute(
            select(NurseSchedule.id).where(NurseSchedule.nurse_id == nurse.id)
        ).first()
        if existing:
            continue
        bounds = scheduling_service.SHIFT_DEFAULTS[shift]
        for weekday in range(5):
            db.add(NurseSchedule(
                nurse_id=nurse.id, weekday=weekday, shift=shift,
                start_time=bounds[0], end_time=bounds[1], ward=ward,
                max_patients=5, is_active=True, valid_from=today - timedelta(days=30),
            ))


def _ensure_care_assignments(db: Session) -> None:
    patient_user = _user(db, "patient1")
    patient = _profile(db, PatientProfile, patient_user.id) if patient_user else None
    if patient is None:
        return
    has_nurse = db.execute(
        select(PatientAssignment.id).where(
            PatientAssignment.patient_id == patient.id, PatientAssignment.role == "NURSE"
        )
    ).first()
    if not has_nurse:
        nurse_user = _user(db, "nurse1")
        nurse = _profile(db, NurseProfile, nurse_user.id) if nurse_user else None
        if nurse:
            db.add(PatientAssignment(patient_id=patient.id, nurse_id=nurse.id, role="NURSE",
                                     condition_status="Stable", status="Active"))
    has_doctor = db.execute(
        select(PatientAssignment.id).where(
            PatientAssignment.patient_id == patient.id, PatientAssignment.role == "DOCTOR"
        )
    ).first()
    if not has_doctor:
        doctor_user = _user(db, "doctor1")
        doctor = _profile(db, DoctorProfile, doctor_user.id) if doctor_user else None
        if doctor:
            db.add(PatientAssignment(patient_id=patient.id, doctor_id=doctor.id, role="DOCTOR",
                                     condition_status="Stable", status="Active"))


def _backfill_links(db: Session) -> None:
    for prescription in db.execute(select(Prescription)).scalars().all():
        pharmacy_service.ensure_queue_entry(db, prescription)
    db.flush()


def seed() -> None:
    init_db()
    db: Session = SessionLocal()
    try:
        _ensure_departments(db)
        for spec in DEMO_USERS:
            _ensure_user(db, spec)
        db.flush()
        # Non-demo (archived/real) accounts stay in the database but are hidden
        # from the admin demo view; their medical records are untouched.
        for user in db.execute(select(User)).scalars().all():
            if user.username not in DEMO_USERNAMES and user.is_demo:
                user.is_demo = False
        _ensure_medicines(db)
        _ensure_settings(db)
        _ensure_staff_schedules(db)
        _ensure_care_assignments(db)
        _backfill_links(db)
        db.commit()
        count = db.execute(select(User).where(User.is_demo.is_(True))).scalars().all()
        print(f"demo seed verified: {len(count)} demo accounts")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("seed complete")
