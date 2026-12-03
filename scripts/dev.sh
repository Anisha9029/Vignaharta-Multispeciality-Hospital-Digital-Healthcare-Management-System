#!/usr/bin/env bash
# ============================================================================
#  Vighnaharta HMS - DEV (starts backend + frontend)
#  Applies DB migrations and seeds demo data before starting the servers.
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
PY="$BACKEND/.venv/bin/python"

if [ ! -x "$PY" ]; then
    echo "ERROR: backend environment missing. Run scripts/setup.sh first."
    exit 1
fi

echo
echo "[1/4] Applying database migrations..."
(cd "$BACKEND" && "$PY" -m app.db.migrate)

echo "[2/4] Seeding demo data (safe to re-run)..."
(cd "$BACKEND" && "$PY" -m app.db.seed.seed) || echo "      WARNING: seeding failed - continuing anyway."

echo "[3/4] Starting backend on http://127.0.0.1:8000 ..."
(cd "$BACKEND" && "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "[4/4] Starting frontend on http://127.0.0.1:5174 ..."
(cd "$FRONTEND" && npm run dev) &
FRONTEND_PID=$!

cleanup() {
    echo
    echo "Stopping dev servers..."
    kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo
echo "============================================================"
echo " Backend  : http://127.0.0.1:8000  (/docs disabled unless DEBUG=true)"
echo " Frontend : http://127.0.0.1:5174/login"
echo " Demo identifiers (password supplied by your administrator):"
echo "   admin | doctor1 | doctor2 | nurse1 | nurse2 | pharma1 | patient1"
echo "============================================================"
echo
wait
