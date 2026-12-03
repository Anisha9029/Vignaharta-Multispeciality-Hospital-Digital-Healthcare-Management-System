#!/usr/bin/env bash
# ============================================================================
#  Vighnaharta HMS - BACKUP
#  Creates a mysqldump of the database + a zip of the storage/uploads folder.
#
#  Usage:  scripts/backup.sh
#  Output: backups/vmh_hms_<YYYYMMDD-HHMMSS>.sql
#          backups/storage_<YYYYMMDD-HHMMSS>.zip
#
#  RESTORE (see docs/OPERATIONS.md):
#    1. mysql -u root vmh_hms < backups/vmh_hms_<stamp>.sql
#    2. unzip storage_<stamp>.zip -d storage/uploads
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# The real work lives in scripts/backup.py so that the Windows and Unix
# entry points share exactly the same logic (and the same .env parsing).
if [ -x "$ROOT/backend/.venv/bin/python" ]; then
    "$ROOT/backend/.venv/bin/python" "$ROOT/scripts/backup.py" "$@"
else
    python3 "$ROOT/scripts/backup.py" "$@"
fi
