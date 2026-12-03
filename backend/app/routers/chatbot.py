"""Deterministic, patient-only hospital assistant.

No LLM, Ollama, OpenAI, RAG, vector store or embedding service is used. Every
reply comes from a fixed intent table plus the signed-in patient's own records.
"""
import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models.clinical import (
    Appointment,
    AppointmentStatus,
    Department,
    MedicalRecord,
    PatientAssignment,
    Prescription,
    Vitals,
)
from app.db.models.scheduling import PharmacyQueue
from app.db.models.system import ChatMessage, ChatSession
from app.db.models.users import NurseProfile, PatientProfile, Role, User
from app.db.session import get_db

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


def require_patient(user: User = Depends(get_current_user)) -> User:
    if user.role != Role.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Chatbot is for patients only."},
        )
    return user


# Seven fixed intents (A-G). Matching order is deterministic.
INTENT_PATTERNS = {
    "appointments": (
        r"\bappointments?\b", r"\bupcoming\b", r"\bconfirmed\b", r"\bpending\b", r"\bcancel\b",
    ),
    "book_appointment": (
        r"\bbook\b", r"\bschedule\b", r"\bslots?\b", r"\bnew appointment\b", r"\bavailable doctor\b",
    ),
    "assigned_nurse": (
        r"\bnurses?\b", r"\bcare instructions?\b", r"\bward\b", r"\bwho is looking after me\b",
    ),
    "prescriptions": (
        r"\bprescriptions?\b", r"\bmedicines?\b", r"\bmedication\b", r"\bpharmacy\b",
        r"\bdispense\b", r"\bdrugs?\b",
    ),
    "records": (
        r"\brecords?\b", r"\breports?\b", r"\bvitals?\b", r"\bhistory\b", r"\bdiagnosis\b", r"\blabs?\b",
    ),
    "hospital_info": (
        r"\bhospital\b", r"\bdepartments?\b", r"\bcontact\b", r"\bhelpline\b", r"\bdirections?\b",
        r"\bvisiting\b", r"\bhours\b", r"\bbill\b",
    ),
}
QUICK_REPLIES = [
    {"label": "My appointments", "message": "What is my appointment status?"},
    {"label": "Book a slot", "message": "I want to book an appointment"},
    {"label": "My nurse", "message": "Who is my assigned nurse?"},
    {"label": "Medicines", "message": "What is my prescription status?"},
    {"label": "Records", "message": "Show my medical records"},
    {"label": "Departments", "message": "Which departments are available?"},
]


def _patient_profile(db: Session, user: User) -> PatientProfile:
    patient = db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user.id)
    ).scalar_one_or_none()
    if patient is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Patient profile missing."})
    return patient


def _classify(text: str) -> str:
    lowered = text.lower()
    for intent in ("book_appointment", "appointments", "assigned_nurse", "prescriptions", "records", "hospital_info"):
        if any(re.search(pattern, lowered) for pattern in INTENT_PATTERNS[intent]):
            return intent
    return "general_support"


def _label(value) -> str:
    return str(value).replace("_", " ").title()


def _appointment_answer(db: Session, patient: PatientProfile) -> dict:
    rows = db.execute(
        select(Appointment, Department)
        .outerjoin(Department, Appointment.department_id == Department.id)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status.in_(
                [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED, AppointmentStatus.CHECKED_IN]
            ),
        )
        .order_by(Appointment.slot_start)
        .limit(5)
    ).all()
    items = [
        {
            "reference": a.appointment_id,
            "when": a.slot_start.isoformat(),
            "department": d.name if d else None,
            "status": _label(a.status.value),
        }
        for a, d in rows
    ]
    if not items:
        return {
            "reply": "You have no upcoming appointments. I can help you book one.",
            "data": {"appointments": []},
            "navigation": "/patient/book",
            "action": "navigate",
        }
    summary = "; ".join(
        f"{i['reference']} on {i['when'][:16]} ({i['status']})" for i in items[:3]
    )
    return {
        "reply": f"Your upcoming appointments: {summary}. A confirmed booking also gets a nurse assignment when a nurse is available.",
        "data": {"appointments": items},
        "navigation": "/patient/appointments",
        "action": "navigate",
    }


def _booking_answer() -> dict:
    return {
        "reply": "Choose a doctor and date on the booking page. Slots come from that doctor's real schedule, excluding breaks, leaves and full slots. The hospital will confirm or reject your request.",
        "data": {},
        "navigation": "/patient/book",
        "action": "navigate",
    }


def _nurse_answer(db: Session, patient: PatientProfile) -> dict:
    row = db.execute(
        select(PatientAssignment, NurseProfile, User)
        .join(NurseProfile, PatientAssignment.nurse_id == NurseProfile.id)
        .join(User, NurseProfile.user_id == User.id)
        .where(
            PatientAssignment.patient_id == patient.id,
            PatientAssignment.status == "Active",
        )
        .order_by(PatientAssignment.assigned_at.desc())
    ).first()
    if row is None:
        return {
            "reply": "You do not have an active nurse assignment. Your nurse is assigned after an appointment is confirmed.",
            "data": {"nurse": None},
            "navigation": "/patient",
            "action": "navigate",
        }
    assignment, nurse, account = row
    return {
        "reply": f"Your assigned nurse is {account.full_name} ({nurse.nurse_id}). Shift: {assignment.shift or 'not set'}; date: {assignment.assignment_date or 'not set'}.",
        "data": {
            "nurse": {
                "name": account.full_name,
                "reference": nurse.nurse_id,
                "shift": assignment.shift,
                "date": assignment.assignment_date.isoformat() if assignment.assignment_date else None,
            }
        },
        "navigation": "/patient",
        "action": "navigate",
    }


def _prescription_answer(db: Session, patient: PatientProfile) -> dict:
    rows = db.execute(
        select(Prescription, PharmacyQueue)
        .outerjoin(PharmacyQueue, PharmacyQueue.prescription_id == Prescription.id)
        .where(Prescription.patient_id == patient.id)
        .order_by(Prescription.created_at.desc())
        .limit(5)
    ).all()
    items = [
        {
            "reference": rx.prescription_id,
            "status": _label(rx.status.value),
            "pharmacy_status": _label(queue.status) if queue else "Not submitted",
        }
        for rx, queue in rows
    ]
    if not items:
        return {
            "reply": "No prescriptions are on file for you yet.",
            "data": {"prescriptions": []},
            "navigation": "/patient/prescriptions",
            "action": "navigate",
        }
    summary = "; ".join(f"{i['reference']} ({i['status']})" for i in items[:3])
    return {
        "reply": f"Your recent prescriptions: {summary}. Dispensed medicines appear in the pharmacy section.",
        "data": {"prescriptions": items},
        "navigation": "/patient/prescriptions",
        "action": "navigate",
    }


def _records_answer(db: Session, patient: PatientProfile) -> dict:
    record_count = db.execute(
        select(func.count(MedicalRecord.id)).where(MedicalRecord.patient_id == patient.id)
    ).scalar() or 0
    vitals_count = db.execute(
        select(func.count(Vitals.id)).where(Vitals.patient_id == patient.id)
    ).scalar() or 0
    return {
        "reply": f"You have {record_count} medical record(s) and {vitals_count} vital reading(s). Open My records to review them or download a summary.",
        "data": {"medical_records": record_count, "vitals": vitals_count},
        "navigation": "/patient/records",
        "action": "navigate",
    }


def _hospital_answer(db: Session) -> dict:
    departments = db.execute(
        select(Department.name).where(Department.is_active.is_(True)).order_by(Department.name)
    ).scalars().all()
    return {
        "reply": "Active departments: "
        + (", ".join(departments) if departments else "none listed")
        + ". For emergencies call 112 or go to the nearest emergency room.",
        "data": {"departments": departments},
        "navigation": "/patient/book",
        "action": "navigate",
    }


def _answer(db: Session, patient: PatientProfile, intent: str) -> dict:
    if intent == "appointments":
        return _appointment_answer(db, patient)
    if intent == "book_appointment":
        return _booking_answer()
    if intent == "assigned_nurse":
        return _nurse_answer(db, patient)
    if intent == "prescriptions":
        return _prescription_answer(db, patient)
    if intent == "records":
        return _records_answer(db, patient)
    if intent == "hospital_info":
        return _hospital_answer(db)
    return {
        "reply": "I can help with appointments, your assigned nurse, prescriptions, records and hospital departments. For medical advice, please consult a doctor; for emergencies call 112.",
        "data": {},
        "navigation": None,
        "action": "none",
    }


@router.post("/message")
def send_message(body: dict, db: Session = Depends(get_db), user: User = Depends(require_patient)):
    text = (body.get("message") or "").strip()
    if not text:
        raise HTTPException(status_code=422, detail={"code": "EMPTY", "message": "Message required."})
    if len(text) > 2000:
        raise HTTPException(status_code=422, detail={"code": "TOO_LONG", "message": "Message too long."})

    from app.chatbot.guardrails import evaluate as guardrails_evaluate

    verdict = guardrails_evaluate(text)
    session = None
    if body.get("session_id") is not None:
        session = db.execute(
            select(ChatSession).where(ChatSession.id == body["session_id"], ChatSession.user_id == user.id)
        ).scalar_one_or_none()
        if session is None:
            raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Chat session not found."})
    if session is None:
        session = ChatSession(user_id=user.id, title=text[:80])
        db.add(session)
        db.commit()
        db.refresh(session)

    db.add(ChatMessage(session_id=session.id, role="user", content=verdict["scrubbed"]))

    if not verdict["allowed"]:
        result = {
            "reply": verdict["response"],
            "data": {},
            "navigation": None,
            "action": "none",
        }
        intent = "general_support"
        provider = "guardrail"
        session.flagged_safety = True
    else:
        intent = _classify(verdict["scrubbed"])
        result = _answer(db, _patient_profile(db, user), intent)
        provider = "rule_based"
        if verdict.get("escalate"):
            result = {
                "reply": "Your message may describe an urgent problem. Please seek immediate medical help or call 112. I can still help with hospital information.",
                "data": {},
                "navigation": None,
                "action": "none",
            }
            intent = "general_support"

    quick_replies = QUICK_REPLIES
    db.add(
        ChatMessage(
            session_id=session.id,
            role="assistant",
            content=result["reply"],
            sources=[],
        )
    )
    db.commit()
    return {
        "session_id": session.id,
        "reply": result["reply"],
        "provider": provider,
        "sources": [],
        "escalated": bool(verdict.get("escalate")),
        "intent": intent,
        "action": result["action"],
        "navigation": result["navigation"],
        "quick_replies": quick_replies,
        "data": result["data"],
    }


@router.post("/feedback")
def feedback(body: dict, db: Session = Depends(get_db), user: User = Depends(require_patient)):
    if body.get("feedback") not in ("up", "down"):
        raise HTTPException(status_code=422, detail={"code": "INVALID", "message": "feedback must be up or down."})
    msg = db.get(ChatMessage, body.get("message_id"))
    if msg is None or msg.role != "assistant":
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Message not found."})
    session = db.get(ChatSession, msg.session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Message not found."})
    msg.feedback = body["feedback"]
    db.commit()
    return {"status": "ok"}


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(require_patient)):
    sessions = (
        db.execute(
            select(ChatSession)
            .where(ChatSession.user_id == user.id)
            .order_by(ChatSession.id.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )
    return [
        {
            "session_id": s.id,
            "title": s.title,
            "flagged": s.flagged_safety,
            "messages": [
                {"role": m.role, "content": m.content, "sources": m.sources}
                for m in db.execute(
                    select(ChatMessage)
                    .where(ChatMessage.session_id == s.id)
                    .order_by(ChatMessage.id)
                )
                .scalars()
                .all()
            ],
        }
        for s in sessions
    ]
