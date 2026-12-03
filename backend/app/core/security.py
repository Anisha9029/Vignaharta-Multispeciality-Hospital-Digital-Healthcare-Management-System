"""Password hashing, JWT issue/verify, OTP helpers, password policy."""
import re
import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


def password_policy_ok(password: str) -> tuple[bool, str]:
    """Min 8 chars, upper, lower, digit, symbol."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password needs an uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password needs a lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password needs a digit."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password needs a symbol."
    return True, ""


def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def create_refresh_token(user_id: int) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=settings.refresh_token_days)
    raw = secrets.token_urlsafe(48)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": sha256(raw.encode()).hexdigest(),
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM), expires.replace(tzinfo=None)


def decode_token(token: str) -> dict:
    """Raises JWTError on invalid/expired token."""
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])


def hash_token(raw: str) -> str:
    return sha256(raw.encode()).hexdigest()


def generate_otp() -> str:
    return f"{secrets.randbelow(1000000):06d}"


def hash_otp(code: str) -> str:
    return sha256((code + settings.secret_key).encode()).hexdigest()


def verify_otp_hash(code: str, hashed: str) -> bool:
    return secrets.compare_digest(hash_otp(code), hashed)
