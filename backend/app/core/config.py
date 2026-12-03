"""Application configuration via environment / .env."""
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_name: str = "Vighnaharta Multispeciality Hospital"
    env: str = "dev"
    # Fail closed: debug diagnostics and one-time codes must be opted into
    # explicitly rather than exposed by a development default.
    debug: bool = False
    secret_key: str = "dev-secret-change-me"
    expose_dev_reset_code: bool = False
    backend_cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    database_url: str = "mysql+pymysql://root:@localhost:3306/vmh_hms"
    hospital_timezone: str = "Asia/Kolkata"

    access_token_minutes: int = 15
    refresh_token_days: int = 7

    storage_dir: str = str(BACKEND_DIR.parent / "storage" / "uploads")
    max_upload_mb: int = 10
    # Optional configured consultation charge. Zero means no consultation line
    # is generated, so no business amount is invented by the application.
    consultation_fee: float = 0.0

    rag_store_dir: str = str(BACKEND_DIR / "app" / "chatbot" / "rag" / "store")
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    ml_synthetic_threshold: int = 2000
    ml_random_seed: int = 42
    ml_min_new_records: int = 20
    ml_artifacts_dir: str = str(BACKEND_DIR / "app" / "ml" / "artifacts")

    # Login rate limiting
    login_max_attempts: int = 5
    login_lockout_minutes: int = 15

    @model_validator(mode="after")
    def _reject_unsafe_production_settings(self) -> "Settings":
        if self.env.lower() in ("prod", "production"):
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            secret = self.secret_key.strip().lower()
            if len(self.secret_key) < 32 or "change-me" in secret or "change_me" in secret:
                raise ValueError("SECRET_KEY must be a long random value in production")
            if self.expose_dev_reset_code:
                raise ValueError("One-time reset codes must not be exposed in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
