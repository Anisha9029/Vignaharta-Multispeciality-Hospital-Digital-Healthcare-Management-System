"""Phase K regression tests: fail-closed configuration and no bundled secrets."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app

ROOT = Path(__file__).resolve().parents[2]
SECRET_LITERALS = ("Pass@0703", "Vigh@HMS123")


def test_security_headers_on_every_response():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert response.headers["Cache-Control"] == "no-store"
    assert "camera=()" in response.headers["Permissions-Policy"]


def test_production_rejects_placeholder_and_short_secrets():
    for secret in ("change-me-to-a-long-random-string", "dev-secret-change-me", "short"):
        with pytest.raises(ValueError):
            Settings(_env_file=None, env="prod", secret_key=secret)
    # A long, non-placeholder value is accepted.
    valid = Settings(_env_file=None, env="prod", secret_key="k" * 64)
    assert valid.secret_key == "k" * 64


def test_production_rejects_debug_and_dev_reset_codes():
    with pytest.raises(ValueError):
        Settings(_env_file=None, env="prod", debug=True, secret_key="k" * 64)
    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            env="prod",
            secret_key="k" * 64,
            expose_dev_reset_code=True,
        )


def test_demo_passwords_are_not_bundled_in_frontend_docs_or_scripts():
    paths: list[Path] = []
    for pattern in ("frontend/src/**/*.ts", "frontend/src/**/*.tsx", "docs/**/*.md", "scripts/*"):
        paths.extend(ROOT.glob(pattern))
    paths.extend([ROOT / "README.md", ROOT / "START_HERE.bat", ROOT / "docker-compose.yml"])

    offenders = []
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for literal in SECRET_LITERALS:
            if literal in text:
                offenders.append(f"{path.relative_to(ROOT)}: {literal}")
    assert offenders == [], "Bundled demo password found: " + ", ".join(offenders)


def test_docker_stack_has_no_default_database_or_app_secret():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "MYSQL_ROOT_PASSWORD: root" not in compose
    assert "SECRET_KEY: change-me" not in compose
    assert "DEBUG: \"true\"" not in compose
