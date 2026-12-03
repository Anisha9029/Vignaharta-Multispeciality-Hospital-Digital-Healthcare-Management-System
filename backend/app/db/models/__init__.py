"""Import all models so Base.metadata is complete."""
from app.db.models.users import (
    AdminProfile,
    DoctorProfile,
    IdCounter,
    NurseProfile,
    OtpCode,
    PatientProfile,
    PharmacistProfile,
    RefreshToken,
    Role,
    User,
)
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    CareInstruction,
    Department,
    Diagnosis,
    DoctorLeave,
    DoctorSchedule,
    MedicalRecord,
    MedicalReport,
    NursingNote,
    PatientAssignment,
    Prescription,
    PrescriptionItem,
    PrescriptionStatus,
    Vitals,
)
from app.db.models.pharmacy import (
    BillItem,
    BillPayment,
    DispensingRecord,
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    PaymentStatus,
    PrescriptionBill,
)
from app.db.models.scheduling import (
    NurseLeave,
    NurseSchedule,
    PharmacyQueue,
)
from app.db.models.system import (
    AuditLog,
    ChatMessage,
    ChatSession,
    DashboardConfig,
    DataQualityIssue,
    Holiday,
    LabelledRecord,
    MlPrediction,
    ModelRegistry,
    ModelTrainingRun,
    Notification,
    SystemSetting,
)

__all__ = [name for name in dir() if not name.startswith("_")]
