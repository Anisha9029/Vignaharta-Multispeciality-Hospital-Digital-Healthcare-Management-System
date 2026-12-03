#!/usr/bin/env python3
"""Backup the VMH HMS database and uploaded files.

Shared implementation behind ``scripts/backup.bat`` and ``scripts/backup.sh``
so both platforms behave identically.

Creates in ``backups/``:

* ``vmh_hms_<YYYYMMDD-HHMMSS>.sql``   - mysqldump of the database
* ``storage_<YYYYMMDD-HHMMSS>.zip``    - zip of ``storage/uploads``

The database connection is read from ``backend/.env`` (``DATABASE_URL``) so
the backup always targets the same database the app uses.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
BACKUP_DIR = ROOT / "backups"
STORAGE_DIR = ROOT / "storage" / "uploads"


def read_database_url() -> str:
    """Read DATABASE_URL from backend/.env, falling back to the app default."""
    env_file = BACKEND_DIR / ".env"
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            if key.strip() == "DATABASE_URL":
                value = value.strip().strip('"').strip("'")
                if value:
                    return value
    return "mysql+pymysql://root:@localhost:3306/vmh_hms"


def parse_db_url(url: str) -> tuple[str, int, str, str, str]:
    """Return (host, port, user, password, database) from a SQLAlchemy URL."""
    # Strip the SQLAlchemy driver prefix: mysql+pymysql:// -> mysql://
    if "://" in url:
        scheme, _, rest = url.partition("://")
        scheme = scheme.split("+", 1)[0]
        rest = f"{scheme}://{rest}"
    parsed = urlparse(rest)
    database = (parsed.path or "").lstrip("/")
    return (
        parsed.hostname or "localhost",
        parsed.port or 3306,
        unquote(parsed.username or "root"),
        unquote(parsed.password or ""),
        database or "vmh_hms",
    )


def find_mysqldump() -> str | None:
    """Locate mysqldump: on PATH, then in the usual XAMPP install location."""
    found = shutil.which("mysqldump")
    if found:
        return found
    candidates = [
        Path(r"C:\xampp\mysql\bin\mysqldump.exe"),
        Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe"),
        Path("/usr/bin/mysqldump"),
        Path("/usr/local/mysql/bin/mysqldump"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def dump_database(url: str, out_file: Path) -> None:
    host, port, user, password, database = parse_db_url(url)
    mysqldump = find_mysqldump()
    if not mysqldump:
        raise RuntimeError(
            "mysqldump was not found. Install MySQL/MariaDB client tools "
            "(XAMPP ships them in C:\\xampp\\mysql\\bin) or add mysqldump to PATH."
        )

    cmd = [
        mysqldump,
        "-h", host,
        "-P", str(port),
        "-u", user,
        "--single-transaction",
        "--routines",
        "--triggers",
        "--default-character-set=utf8mb4",
    ]
    if password:
        cmd.append(f"-p{password}")
    cmd.append(database)

    with out_file.open("w", encoding="utf-8", newline="") as handle:
        result = subprocess.run(cmd, stdout=handle, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"mysqldump failed: {result.stderr.strip()}")


def zip_storage(out_file: Path) -> bool:
    """Zip the uploads folder. Returns False when there is nothing to archive."""
    if not STORAGE_DIR.exists():
        return False
    files = [p for p in STORAGE_DIR.rglob("*") if p.is_file()]
    if not files:
        return False
    with zipfile.ZipFile(out_file, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(STORAGE_DIR))
    return True


def main() -> int:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    sql_file = BACKUP_DIR / f"vmh_hms_{stamp}.sql"
    zip_file = BACKUP_DIR / f"storage_{stamp}.zip"

    print()
    print("=" * 64)
    print(" Vighnaharta HMS - Backup")
    print("=" * 64)

    url = read_database_url()
    host, port, user, _password, database = parse_db_url(url)
    print(f" Database : {user}@{host}:{port}/{database}")
    print(f" Output   : {BACKUP_DIR}")
    print()

    try:
        print(" [1/2] Dumping database...")
        dump_database(url, sql_file)
        print(f"       Wrote {sql_file.name} ({sql_file.stat().st_size:,} bytes)")
    except Exception as exc:  # noqa: BLE001 - surface a clean message to the user
        print(f"       ERROR: {exc}")
        return 1

    print(" [2/2] Archiving uploaded reports...")
    if zip_storage(zip_file):
        print(f"       Wrote {zip_file.name} ({zip_file.stat().st_size:,} bytes)")
    else:
        print("       No uploaded files to archive - skipped.")

    print()
    print("=" * 64)
    print(" Backup complete. Restore steps: docs/OPERATIONS.md")
    print("=" * 64)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
