"""Domain schemas: appointments, prescriptions, vitals, pharmacy, notifications."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class AppointmentBookRequest(BaseModel):
    doctor_id: int
    department_id: int | None = None
    slot_start: datetime
    reason: str | None = Field(default=None, max_length=255)
    is_follow_up: bool = False


class AppointmentOut(BaseModel):
    appointment_id: str
    doctor_id: int
    patient_id: int
    slot_start: datetime
    status: str
    reason: str | None = None
    doctor_name: str | None = None
    patient_name: str | None = None
    department: str | None = None

    model_config = {"from_attributes": True}


class SlotOut(BaseModel):
    slot_start: datetime
    slot_end: datetime | None = None
    available: bool
    booked: int = 0
    capacity: int = 1
    shift: str | None = None


class SlotsResponse(BaseModel):
    slots: list[SlotOut]
    message: str | None = None


class DiagnosisIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    notes: str | None = None
    diagnosed_on: date | None = None


class PrescriptionItemIn(BaseModel):
    medicine_id: int
    dosage: str | None = None
    frequency: str | None = None
    duration_days: int | None = Field(default=None, ge=1, le=365)
    quantity: int = Field(default=1, ge=1)
    instructions: str | None = None


class ConsultationRequest(BaseModel):
    symptoms: str | None = None
    symptom_duration: str | None = Field(default=None, max_length=80)
    observations: str | None = None
    doctor_notes: str | None = None
    advice: str | None = None
    follow_up_date: date | None = None
    diagnoses: list[DiagnosisIn] = Field(default_factory=list)
    prescription_items: list[PrescriptionItemIn] = Field(default_factory=list)
    complete: bool = False
    # Explicit amendment of an already-completed consultation requires a reason;
    # the original completion stays in the audit log.
    amend: bool = False
    amendment_reason: str | None = Field(default=None, max_length=255)
    # Existing uploaded reports to attach to this encounter.
    attachment_report_ids: list[str] = Field(default_factory=list)


class NursingCareRecordIn(BaseModel):
    patient_id: int
    care_details: str = Field(min_length=2, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)
    encounter_id: int | None = None
    status: str = Field(default="PENDING", max_length=16)


class NursingCareCompleteIn(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)


class PrescriptionItemOut(BaseModel):
    medicine_id: int
    medicine_name: str
    dosage: str | None = None
    frequency: str | None = None
    duration_days: int | None = None
    quantity: int
    quantity_dispensed: int
    instructions: str | None = None


class PrescriptionOut(BaseModel):
    prescription_id: str
    patient_id: int
    doctor_id: int
    status: str
    created_at: datetime
    items: list[PrescriptionItemOut] = []

    model_config = {"from_attributes": True}


class PrescriptionCreate(BaseModel):
    """Body for a standalone prescription issued from the consultation screen."""

    patient_id: int
    items: list[PrescriptionItemIn] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=255)


class VitalsIn(BaseModel):
    patient_id: int
    temperature_c: float | None = Field(default=None, ge=25, le=45)
    bp_systolic: int | None = Field(default=None, ge=40, le=320)
    bp_diastolic: int | None = Field(default=None, ge=20, le=220)
    heart_rate: int | None = Field(default=None, ge=15, le=260)
    spo2: int | None = Field(default=None, ge=40, le=100)
    respiratory_rate: int | None = Field(default=None, ge=5, le=80)
    weight_kg: float | None = Field(default=None, ge=0.5, le=400)
    height_cm: float | None = Field(default=None, ge=30, le=260)
    blood_sugar: float | None = Field(default=None, ge=10, le=800)
    pain_level: int | None = Field(default=None, ge=0, le=10)
    encounter_id: int | None = None
    recorded_at: datetime | None = None
    observations: str | None = None
    care_notes: str | None = None
    confirm_abnormal: bool = False


class VitalsOut(BaseModel):
    id: int
    patient_id: int
    temperature_c: float | None = None
    bp_systolic: int | None = None
    bp_diastolic: int | None = None
    heart_rate: int | None = None
    spo2: int | None = None
    respiratory_rate: int | None = None
    weight_kg: float | None = None
    height_cm: float | None = None
    bmi: float | None = None
    blood_sugar: float | None = None
    pain_level: int | None = None
    observations: str | None = None
    care_notes: str | None = None
    assignment_id: int | None = None
    doctor_id: int | None = None
    encounter_id: int | None = None
    recorded_by_user_name: str | None = None
    is_abnormal: bool
    abnormal_reasons: str | None = None
    original_values: str | None = None
    edited_at: datetime | None = None
    recorded_at: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    title: str
    body: str
    category: str | None = None
    link: str | None = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DispenseItemIn(BaseModel):
    prescription_item_id: int
    batch_id: int
    quantity: int = Field(ge=1)


class DispenseRequest(BaseModel):
    items: list[DispenseItemIn] = Field(min_length=1)


class BillPaymentRequest(BaseModel):
    """Optional body for recording a bill payment; omitted amount pays the balance."""

    amount: Decimal | None = Field(default=None, gt=0)
    method: str = Field(default="CASH", max_length=24)
    reference: str | None = Field(default=None, max_length=80)
    idempotency_key: str | None = Field(default=None, max_length=80)


class AssignNurseRequest(BaseModel):
    nurse_id: int
    assignment_date: date | None = None
    start_time: str | None = Field(default=None, max_length=5)
    end_time: str | None = Field(default=None, max_length=5)
    shift: str | None = Field(default=None, max_length=16)
    notes: str | None = Field(default=None, max_length=512)


class NurseAssignmentCreate(BaseModel):
    patient_id: int
    nurse_id: int
    appointment_id: int | None = None
    assignment_date: date | None = None
    start_time: str | None = Field(default=None, max_length=5)   # "09:00"
    end_time: str | None = Field(default=None, max_length=5)     # "17:00"
    shift: str | None = Field(default=None, max_length=16)       # Morning/Afternoon/Evening/Night
    notes: str | None = Field(default=None, max_length=512)


class NurseAssignmentUpdate(BaseModel):
    nurse_id: int | None = None
    appointment_id: int | None = None
    assignment_date: date | None = None
    start_time: str | None = Field(default=None, max_length=5)
    end_time: str | None = Field(default=None, max_length=5)
    shift: str | None = Field(default=None, max_length=16)
    status: str | None = Field(default=None, max_length=16)
    notes: str | None = Field(default=None, max_length=512)
    condition_status: str | None = Field(default=None, max_length=16)


class NurseAssignmentOut(BaseModel):
    id: int
    patient_id: int
    patient_ref: str | None = None
    patient_name: str | None = None
    nurse_id: int | None = None
    nurse_ref: str | None = None
    nurse_name: str | None = None
    doctor_id: int | None = None
    appointment_id: int | None = None
    appointment_ref: str | None = None
    assignment_date: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    shift: str | None = None
    status: str
    notes: str | None = None
    condition_status: str
    condition_remarks: str | None = None
    assigned_at: str

    model_config = {"from_attributes": True}
