"""Clinical entities: departments, schedules, appointments, records, prescriptions, vitals."""
import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    func,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.db.models.users import Role, User


class AppointmentStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CHECKED_IN = "CHECKED_IN"
    IN_CONSULTATION = "IN_CONSULTATION"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    RESCHEDULED = "RESCHEDULED"
    NO_SHOW = "NO_SHOW"


class PrescriptionStatus(str, enum.Enum):
    ISSUED = "ISSUED"
    PARTIALLY_DISPENSED = "PARTIALLY_DISPENSED"
    DISPENSED = "DISPENSED"
    CANCELLED = "CANCELLED"


class Department(TimestampMixin, Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    head_doctor_id: Mapped[int | None] = mapped_column(
        # Circular FK: departments.head_doctor_id -> doctors.id and
        # doctors.department_id -> departments.id. use_alter=True makes this
        # constraint be created via a separate ALTER TABLE after both tables
        # exist, which is what MySQL requires for a cyclic reference.
        ForeignKey("doctors.id", use_alter=True),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class DoctorSchedule(TimestampMixin, Base):
    __tablename__ = "doctor_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)  # 0=Monday
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)  # "09:00"
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    slot_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Configurable shift metadata. Defaults keep existing rows bookable.
    shift: Mapped[str | None] = mapped_column(String(16), nullable=True)
    break_start: Mapped[str | None] = mapped_column(String(5), nullable=True)
    break_end: Mapped[str | None] = mapped_column(String(5), nullable=True)
    max_per_slot: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)


class DoctorLeave(Base):
    __tablename__ = "doctor_leaves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Date] = mapped_column(Date, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Inactive leave is retained as history but no longer blocks bookings.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )


class Appointment(TimestampMixin, Base):
    __tablename__ = "appointments"
    # Capacity is enforced by appointment_service under a doctor row lock so
    # max_per_slot can be configured per schedule; there is no single-slot
    # database unique constraint.

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    appointment_id: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True, index=True)
    slot_start: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus), default=AppointmentStatus.PENDING, nullable=False, index=True
    )
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_follow_up: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")


class MedicalRecord(TimestampMixin, Base):
    __tablename__ = "medical_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    appointment_id: Mapped[int | None] = mapped_column(ForeignKey("appointments.id"), nullable=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    doctor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    is_draft: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")


class Diagnosis(TimestampMixin, Base):
    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    record_id: Mapped[int | None] = mapped_column(ForeignKey("medical_records.id"), nullable=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    diagnosed_on: Mapped[Date] = mapped_column(Date, nullable=False, index=True)

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")


class Prescription(TimestampMixin, Base):
    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prescription_id: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    appointment_id: Mapped[int | None] = mapped_column(ForeignKey("appointments.id"), nullable=True)
    record_id: Mapped[int | None] = mapped_column(ForeignKey("medical_records.id"), nullable=True)
    status: Mapped[PrescriptionStatus] = mapped_column(
        Enum(PrescriptionStatus), default=PrescriptionStatus.ISSUED, nullable=False, index=True
    )
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")
    bill = relationship("PrescriptionBill", back_populates="prescription")

    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")


    consultation = relationship(
        "Consultation",
        back_populates="prescription",
        uselist=False,
        primaryjoin="Consultation.prescription_id == Prescription.prescription_id",
    )

    def can_access(self, user: User) -> bool:
        """Object-level policy. Prescriptions are exposed to the prescriber,
        the patient (through their own portal), pharmacists for dispensing and
        admins. This helper complements - never replaces - router role gates.
        """
        if user.role in (Role.ADMIN, Role.PHARMACIST):
            return True
        if user.role == Role.DOCTOR:
            return user.doctor is not None and user.doctor.id == self.doctor_id
        if user.role == Role.PATIENT:
            return user.patient is not None and user.patient.id == self.patient_id
        return False



class PrescriptionItem(Base):
    __tablename__ = "prescription_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prescription_id: Mapped[int] = mapped_column(
        ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id"), nullable=False, index=True)
    dosage: Mapped[str | None] = mapped_column(String(60), nullable=True)
    frequency: Mapped[str | None] = mapped_column(String(60), nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    instructions: Mapped[str | None] = mapped_column(String(255), nullable=True)
    quantity_dispensed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    prescription = relationship("Prescription", back_populates="items")
    medicine = relationship("Medicine")


class Vitals(TimestampMixin, Base):
    __tablename__ = "vitals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    bp_systolic: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bp_diastolic: Mapped[int | None] = mapped_column(Integer, nullable=True)
    heart_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spo2: Mapped[int | None] = mapped_column(Integer, nullable=True)
    respiratory_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    bmi: Mapped[float | None] = mapped_column(Float, nullable=True)
    blood_sugar: Mapped[float | None] = mapped_column(Float, nullable=True)
    pain_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    assignment_id: Mapped[int | None] = mapped_column(ForeignKey("patient_assignments.id"), nullable=True, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True, index=True)
    # The consultation/encounter this reading belongs to, when one exists.
    encounter_id: Mapped[int | None] = mapped_column(ForeignKey("consultations.id"), nullable=True, index=True)
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    care_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_abnormal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    abnormal_reasons: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Append-only correction trail: the original readings are snapshotted as JSON
    # before an edit so nothing is silently overwritten.
    original_values: Mapped[str | None] = mapped_column(Text, nullable=True)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    edited_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    patient = relationship("PatientProfile")
    recorder = relationship("User", foreign_keys=[recorded_by])


class MedicalReport(TimestampMixin, Base):
    __tablename__ = "medical_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    report_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    stored_path: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    report_date: Mapped[Date] = mapped_column(Date, nullable=False, index=True)
    # Extended metadata for authenticated upload/download. Existing rows keep
    # NULL values; new uploads always populate these fields.
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True, index=True)
    is_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    category: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    consultation_id: Mapped[int | None] = mapped_column(
        ForeignKey("consultations.id"), nullable=True, index=True
    )

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")


class NursingNote(Base):
    __tablename__ = "nursing_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    nurse_id: Mapped[int] = mapped_column(ForeignKey("nurses.id"), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False)

    patient = relationship("PatientProfile")
    nurse = relationship("NurseProfile")


class CareInstruction(TimestampMixin, Base):
    __tablename__ = "care_instructions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")



class Consultation(Base):
    __tablename__ = "consultations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    appointment_id: Mapped[str] = mapped_column(
        None,
        String(24),
        ForeignKey("appointments.appointment_id"),
        unique=True,
        nullable=False,
        index=True,
    )
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False, index=True)
    chief_complaint: Mapped[str | None] = mapped_column(Text, nullable=True)
    symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    symptom_duration: Mapped[str | None] = mapped_column(String(80), nullable=True)
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    diagnosis: Mapped[str | None] = mapped_column(String(255), nullable=True)
    treatment_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    advice: Mapped[str | None] = mapped_column(Text, nullable=True)
    doctor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    amended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    amendment_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    diagnoses: Mapped[list["ConsultationDiagnosis"]] = relationship(
        "ConsultationDiagnosis", back_populates="consultation", cascade="all, delete-orphan"
    )
    prescription_id: Mapped[str | None] = mapped_column(
        None,
        String(24),
        ForeignKey("prescriptions.prescription_id"),
        index=True,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)  # draft | complete
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    patient = relationship("PatientProfile")
    doctor = relationship("DoctorProfile")
    appointment = relationship("Appointment")
    prescription = relationship(
        "Prescription", back_populates="consultation", uselist=False
    )

    def can_access(self, user: User) -> bool:
        """Only the treating doctor (or an administrator) may open a consultation."""
        if user.role == Role.ADMIN:
            return True
        if user.role != Role.DOCTOR or user.doctor is None:
            return False
        return user.doctor.id == self.doctor_id


class ConsultationDiagnosis(Base):
    __tablename__ = "consultation_diagnoses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    consultation_id: Mapped[int] = mapped_column(
        ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    consultation = relationship("Consultation", back_populates="diagnoses")


class PatientAssignment(Base):
    """Nurse (and doctor) assignment to patients with scheduling.

    The previous ``uq_patient_nurse_role`` unique constraint blocked multiple
    assignments for the same patient/nurse pair over time. It has been removed
    in favour of explicit overlap validation in the service layer so a nurse
    can be scheduled for the same patient on different dates/shifts.
    """

    __tablename__ = "patient_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    nurse_id: Mapped[int | None] = mapped_column(ForeignKey("nurses.id"), nullable=True, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True, index=True)
    role: Mapped[str] = mapped_column(String(16), default="NURSE", nullable=False)  # NURSE | DOCTOR
    condition_status: Mapped[str] = mapped_column(String(16), default="Stable", nullable=False)
    condition_remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Scheduling fields
    assignment_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    start_time: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "09:00"
    end_time: Mapped[str | None] = mapped_column(String(5), nullable=True)    # "17:00"
    shift: Mapped[str | None] = mapped_column(String(16), nullable=True)      # Morning/Afternoon/Evening/Night
    status: Mapped[str] = mapped_column(String(16), default="Active", nullable=False)  # Active/Cancelled/Completed
    notes: Mapped[str | None] = mapped_column(String(512), nullable=True)     # care instructions / notes
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True, index=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False
    )

    patient = relationship("PatientProfile")
    nurse = relationship("NurseProfile")
    doctor = relationship("DoctorProfile")
    appointment = relationship("Appointment")


class NursingCareRecord(TimestampMixin, Base):
    """A task-oriented nursing care entry with an explicit workflow status.

    These are nurse-authored records. Doctors can read them but never edit them,
    which keeps the doctor-authored clinical narrative separate from nursing
    documentation. ``encounter_id`` links the care entry to the consultation it
    supports when one is known.
    """

    __tablename__ = "nursing_care_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    nurse_id: Mapped[int] = mapped_column(ForeignKey("nurses.id"), nullable=False, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id"), nullable=True)
    assignment_id: Mapped[int | None] = mapped_column(
        ForeignKey("patient_assignments.id"), nullable=True
    )
    encounter_id: Mapped[int | None] = mapped_column(
        ForeignKey("consultations.id"), nullable=True
    )
    care_details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="PENDING", nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    completed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    patient = relationship("PatientProfile")
    nurse = relationship("NurseProfile")
    doctor = relationship("DoctorProfile")


