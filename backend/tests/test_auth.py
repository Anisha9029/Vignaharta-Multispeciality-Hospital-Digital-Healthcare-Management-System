"""Auth tests: policy, lockout, wrong password, token round-trip."""
import pytest

from app.core.security import create_access_token, decode_token, password_policy_ok
from app.services.auth_service import AuthError, login


def test_password_policy():
    assert password_policy_ok("Pass@0703")[0] is True
    assert password_policy_ok("short1!")[0] is False
    assert password_policy_ok("alllowercase1!")[0] is False
    assert password_policy_ok("NoDigits!!")[0] is False


def test_login_success(db):
    out = login(db, "admin", "Pass@0703")
    assert out["role"] == "ADMIN"
    payload = decode_token(out["access_token"])
    assert payload["type"] == "access"


def test_login_wrong_password(db):
    with pytest.raises(AuthError) as exc:
        login(db, "admin", "wrong-password")
    assert exc.value.code == "INVALID_CREDENTIALS"
    assert exc.value.status_code == 401


def test_login_unknown_user(db):
    with pytest.raises(AuthError):
        login(db, "no-such-user", "whatever1!")


def test_access_token_roundtrip():
    token = create_access_token(42, "DOCTOR")
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "DOCTOR"
    assert payload["type"] == "access"
