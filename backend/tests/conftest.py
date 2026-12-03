"""Pytest config: uses the real dev database in a transaction-rollback style where possible.
Tests are ordered to avoid clobbering seed data."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal, init_db  # noqa: E402


@pytest.fixture(scope="session")
def db():
    init_db()
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="session")
def admin_token(db):
    from app.services.auth_service import login

    return login(db, "admin", "Pass@0703")["access_token"]


@pytest.fixture(scope="session")
def patient_token(db):
    from app.services.auth_service import login

    return login(db, "patient1", "Pass@0703")["access_token"]


@pytest.fixture(scope="session")
def nurse_token(db):
    from app.services.auth_service import login

    return login(db, "nurse1", "Pass@0703")["access_token"]


@pytest.fixture(scope="session")
def doctor_token(db):
    from app.services.auth_service import login

    return login(db, "doctor1", "Pass@0703")["access_token"]


@pytest.fixture(scope="session")
def doctor2_token(db):
    from app.services.auth_service import login

    return login(db, "doctor2", "Pass@0703")["access_token"]


@pytest.fixture(scope="session")
def pharmacist_token(db):
    from app.services.auth_service import login

    return login(db, "pharma1", "Pass@0703")["access_token"]
