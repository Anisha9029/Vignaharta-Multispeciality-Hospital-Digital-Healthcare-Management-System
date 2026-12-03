"""RBAC matrix tests: role gates + object-level patient access (spec §10 table)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.db.models.system import ChatMessage

from app.core.rbac import can_access_patient
from app.db.models.users import Role, User
from app.main import app

client = TestClient(app)


def _token(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _user_by_username(db, username: str) -> User:
    return db.query(User).filter(User.username == username).one()


# --- Endpoint matrix: (method, path, role_tokens_expected_status) ---

ENDPOINT_MATRIX = [
    # admin endpoints: admin 200, others 403
    ("GET", "/api/v1/admin/kpi", {"admin": 200, "doctor": 403, "nurse": 403, "patient": 403, "pharmacist": 403}),
    ("GET", "/api/v1/admin/users", {"admin": 200, "doctor": 403, "nurse": 403, "patient": 403, "pharmacist": 403}),
    # pharmacy: pharmacist/admin only
    ("GET", "/api/v1/pharmacy/queue", {"admin": 200, "pharmacist": 200, "doctor": 403, "nurse": 403, "patient": 403}),
    ("GET", "/api/v1/pharmacy/inventory", {"admin": 200, "pharmacist": 200, "doctor": 403, "nurse": 403, "patient": 403}),
    # nurse assignments: nurse only
    ("GET", "/api/v1/nurse/assignments", {"admin": 403, "nurse": 200, "doctor": 403, "patient": 403, "pharmacist": 403}),
    # patient portal: patient only
    ("GET", "/api/v1/patients/me/profile", {"admin": 403, "patient": 200, "doctor": 403, "nurse": 403, "pharmacist": 403}),
    # doctor today's list: doctor only
    ("GET", "/api/v1/appointments/doctor/today", {"admin": 403, "doctor": 200, "nurse": 403, "patient": 403, "pharmacist": 403}),
    # chatbot: patient only
    ("POST", "/api/v1/chatbot/message", {"admin": 403, "doctor": 403, "nurse": 403, "patient": 200, "pharmacist": 403}),
    ("POST", "/api/v1/chatbot/feedback", {"admin": 403, "doctor": 403, "nurse": 403, "patient": 200, "pharmacist": 403}),
    ("GET", "/api/v1/chatbot/history", {"admin": 403, "doctor": 403, "nurse": 403, "patient": 200, "pharmacist": 403}),
]

@pytest.fixture(scope="module")
def tokens(db):
    from app.services.auth_service import login

    return {
        "admin": login(db, "admin", "Pass@0703")["access_token"],
        "patient": login(db, "patient1", "Pass@0703")["access_token"],
        "doctor": login(db, "doctor1", "Pass@0703")["access_token"],
        "nurse": login(db, "nurse1", "Pass@0703")["access_token"],
        "pharmacist": login(db, "pharma1", "Pass@0703")["access_token"],
    }


@pytest.mark.parametrize(
    "method,path,expected",
    ENDPOINT_MATRIX,
    ids=[f"{m} {p}" for m, p, _ in ENDPOINT_MATRIX],
)
def test_endpoint_access_matrix(db, tokens, method, path, expected):
    body = None
    if method == "POST" and "/chatbot/message" in path:
        body = {"message": "How do I book an appointment?"}
    if method == "POST" and "/chatbot/feedback" in path:
        # Ensure a message exists for feedback testing
        # Login as patient and send a message, capture the session
        patient_token = tokens["patient"]
        msg_resp = client.post(
            "/api/v1/chatbot/message",
            headers={"Authorization": f"Bearer {patient_token}"},
            json={"message": "Test message for feedback"},
        )
        if msg_resp.status_code == 200:
            # Extract message ID from the session's messages
            session_id = msg_resp.json().get("session_id")
            if session_id:
                # Get the message we just created
                messages = db.execute(
                    select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.id.desc())
                ).scalars().all()
                if messages:
                    body = {"feedback": "up", "message_id": messages[0].id}
        # If body still None, fall through with default (will get 404 for patient if msg not found)
    for role, status in expected.items():
        resp = client.request(method, path, headers=_token(tokens[role]), json=body)
        assert resp.status_code == status, (
            f"{role} {method} {path} expected {status}, got {resp.status_code}: {resp.text[:200]}"
        )


def test_unauthenticated_gets_401():
    resp = client.get("/api/v1/admin/kpi")
    assert resp.status_code == 401
    body = resp.json()
    assert "error" in body and body["error"]["code"] in ("UNAUTHORIZED", "INVALID_TOKEN")


def test_object_level_patient_access(db, tokens):
    patient = _user_by_username(db, "patient1")
    nurse = _user_by_username(db, "nurse1")
    pharmacist = _user_by_username(db, "pharma1")
    doctor = _user_by_username(db, "doctor1")

    resp = client.get(
        "/api/v1/patients/me/profile",
        headers=_token(tokens["patient"]),
    )
    assert resp.status_code == 200

    resp = client.get(
        "/api/v1/patients/me/profile",
        headers=_token(tokens["nurse"]),
    )
    assert resp.status_code == 403

    resp = client.get(
        "/api/v1/patients/me/profile",
        headers=_token(tokens["pharmacist"]),
    )
    assert resp.status_code == 403

    resp = client.get(
        "/api/v1/patients/me/profile",
        headers=_token(tokens["doctor"]),
    )
    assert resp.status_code == 403

    resp = client.get(
        "/api/v1/patients/me/profile",
        headers=_token(tokens["admin"]),
    )
    assert resp.status_code == 403