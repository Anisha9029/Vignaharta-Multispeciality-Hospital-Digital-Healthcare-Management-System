#!/usr/bin/env bash
# ============================================================================
#  Vighnaharta HMS - SETUP (one-time)
#  Creates the venv, installs backend + frontend deps, prepares the .env.
#  Safe to re-run: every step is idempotent.
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
PY="$BACKEND/.venv/bin/python"

echo
echo "============================================================"
echo " Vighnaharta HMS - Setup"
echo "============================================================"
echo

echo "[1/4] Python virtual environment..."
if [ ! -x "$PY" ]; then
    python3 -m venv "$BACKEND/.venv"
    echo "      Virtual environment created."
else
    echo "      Virtual environment already exists."
fi

echo "[2/4] Backend Python packages..."
if ! "$PY" -c "import fastapi, sqlalchemy, alembic" >/dev/null 2>&1; then
    "$PY" -m pip install --quiet --upgrade pip
    "$PY" -m pip install --quiet -r "$BACKEND/requirements.txt"
    echo "      Packages installed."
else
    echo "      Packages already installed."
fi

echo "[3/4] Environment file..."
if [ ! -f "$BACKEND/.env" ]; then
    cp "$BACKEND/.env.example" "$BACKEND/.env"
    echo "      Created backend/.env from .env.example"
else
    echo "      backend/.env already exists (left untouched)."
fi

echo "[4/4] Frontend packages..."
if [ ! -d "$FRONTEND/node_modules" ]; then
    (cd "$FRONTEND" && npm install --no-audit --no-fund)
    echo "      Packages installed."
else
    echo "      node_modules already present."
fi

echo
echo "============================================================"
echo " Setup complete."
echo " Next: run scripts/dev.sh  (or ./START_HERE.sh)"
echo "============================================================"
echo
