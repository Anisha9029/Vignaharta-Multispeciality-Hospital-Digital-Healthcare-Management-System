"""Phase B regression tests: auth/session hardening and staff management.

Runs on an isolated in-memory SQLite database so demo accounts are never
modified. Every case creates only the temporary rows it needs.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models  # noqa: F401 - register all tables
from app.db.base import Base
from app.db.models.users import AdminProfile, DoctorProfile, Role, User
from app.db.session import get_db
from app.main import app
from app.services import auth_service

PASSWORD = "Pass@0703"


@pytest.fixture
def ctx():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = factory()

    def add_user(username: str, role: Role, is_demo: bool = False, public_id: str | None = None) -> User:
        user = User(
            public_id=public_id or f"T-{username}",
            username=username,
            password_hash=auth_service.hash_password(PASSWORD),
            full_name=username.title(),
            role=role,
            is_active=True,
            is_demo=is_demo,
        )
        db.add(user)
        db.flush()
        if role == Role.ADMIN:
            db.add(AdminProfile(user_id=user.id, admin_id=f"ADM-{user.id:04d}"))
        if role == Role.DOCTOR:
            db.add(DoctorProfile(user_id=user.id, doctor_id=f"DOC-{user.id:04d}"))
        db.commit()
        return user

    admin = add_user("admin", Role.ADMIN)
    mixed_case = add_user("MixedCaseUser", Role.DOCTOR)

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {auth_service.login(db, 'admin', PASSWORD)['access_token']}"}
    try:
        yield client, db, headers, admin, mixed_case
    finally:
        app.dependency_overrides.clear()
        db.close()
        engine.dispose()


def test_login_is_case_insensitive(ctx):
    client, db, _, _, mixed_case = ctx
    out = auth_service.login(db, "mixedcaseuser", PASSWORD)
    assert out["role"] == "DOCTOR"
    assert out["public_id"] == mixed_case.public_id


def test_logout_cannot_revoke_another_users_session(ctx):
    client, db, headers, _, _ = ctx
    admin_refresh = auth_service.login(db, "admin", PASSWORD)["refresh_token"]
    other_refresh = auth_service.login(db, "MixedCaseUser", PASSWORD)["refresh_token"]
    response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": other_refresh},
        headers=headers,
    )
    assert response.status_code == 403
    token_row = db.execute(
        select(auth_service.RefreshToken).where(
            auth_service.RefreshToken.token_hash == auth_service.hash_token(other_refresh)
        )
    ).scalar_one()
    assert token_row.revoked is False

    own = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": admin_refresh},
        headers=headers,
    )
    assert own.status_code == 200


def test_users_list_includes_newly_created_accounts(ctx):
    client, db, headers, _, mixed_case = ctx
    rows = client.get("/api/v1/admin/users", headers=headers).json()
    assert any(row["username"] == "mixedcaseuser" or row["id"] == mixed_case.id for row in rows)


def test_admin_edit_rejects_duplicate_username(ctx):
    client, db, headers, _, _ = ctx
    duplicate = client.put(
        "/api/v1/admin/users/2",
        json={"username": "ADMIN"},
        headers=headers,
    )
    assert duplicate.status_code == 409
    db.expire_all()
    target = db.get(User, 2)
    assert target.username == "MixedCaseUser"


def test_admin_reset_revokes_refresh_tokens(ctx):
    client, db, headers, _, _ = ctx
    refresh = auth_service.login(db, "MixedCaseUser", PASSWORD)["refresh_token"]
    response = client.post(
        "/api/v1/admin/users/2/reset-password",
        json={"new_password": "NewPass@123"},
        headers=headers,
    )
    assert response.status_code == 200
    row = db.execute(
        select(auth_service.RefreshToken).where(
            auth_service.RefreshToken.token_hash == auth_service.hash_token(refresh)
        )
    ).scalar_one()
    assert row.revoked is True
    with pytest.raises(auth_service.AuthError):
        auth_service.login(db, "mixedcaseuser", PASSWORD)


def test_last_active_admin_cannot_be_deactivated(ctx):
    from fastapi import HTTPException

    from app.services import admin_service

    client, db, headers, admin, _ = ctx
    with pytest.raises(HTTPException) as exc:
        admin_service.ensure_not_last_admin(db, admin, "deactivate")
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "LAST_ADMIN"
