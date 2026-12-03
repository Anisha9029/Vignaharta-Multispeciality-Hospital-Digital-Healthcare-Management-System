# Operations Guide — Vighnaharta Multispeciality Hospital, Rahuri

Everything runs **locally**. No cloud APIs, no external CDNs, no telemetry.

---

## 1. Requirements

| Tool | Version | Notes |
|---|---|---|
| Python | 3.11+ | Backend runtime |
| Node.js | 18+ | Frontend build/dev server |
| MySQL / MariaDB | 8.0 / 10.4 | XAMPP is fine (`C:\xampp\mysql\bin`) |

---

## 2. One-command start

**Windows** — double-click `START_HERE.bat`, or:

```bat
scripts\setup.bat
scripts\dev.bat
```

**macOS / Linux**:

```bash
./scripts/setup.sh
./scripts/dev.sh
```

`setup` is idempotent: it creates the venv, installs the Python and npm
packages and creates `backend/.env` from `.env.example`. It needs internet
access once; after that the app runs fully offline.

`dev` applies migrations (`alembic upgrade head`), seeds demo data and starts
both servers:

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5174/login |
| Backend API | http://127.0.0.1:8000 |
| API docs | Disabled by default (`DEBUG=false`); set `DEBUG=true` locally only if interactive docs are needed |

### Demo logins

The password is supplied by the local administrator/seed process and is never stored in documentation.

| Username | Role |
|---|---|
| `admin` | ADMIN |
| `doctor1`, `doctor2` | DOCTOR |
| `nurse1`, `nurse2` | NURSE |
| `pharma1` | PHARMACIST |
| `patient1` | PATIENT |

### Docker (optional alternative)

Copy `.env.example` to `.env` and set `MYSQL_ROOT_PASSWORD` and a long random `SECRET_KEY` first. Compose fails fast when these are missing; it does not ship default credentials.

```bash
docker compose up -d          # MySQL + backend + frontend
docker compose up -d db       # MySQL only
```

---

## 3. Database migrations

Alembic is the source of truth for the schema.

```bash
cd backend

# Apply all pending migrations (the recommended way)
.venv/Scripts/python -m app.db.migrate

# Create a new migration after changing the SQLAlchemy models
.venv/Scripts/python -m alembic revision --autogenerate -m "describe the change"

# Inspect without applying
.venv/Scripts/python -m app.db.migrate --status
.venv/Scripts/python -m alembic history

# Roll back one revision / all the way
.venv/Scripts/python -m app.db.migrate --downgrade -1
.venv/Scripts/python -m app.db.migrate --downgrade base
```

The database URL always comes from `backend/.env`, so migrations and the
running application can never drift apart.

`app.db.migrate` is a thin wrapper around Alembic that adds one safety net:
if the database already contains every table the models declare (i.e. it was
created by the old `create_all()` path and has no `alembic_version` table), it
**stamps** the database as migrated instead of failing with
"table already exists". Empty databases are migrated normally.

> **Circular FK note.** `departments.head_doctor_id` ↔ `doctors.department_id`
> form a cycle and the department side uses `use_alter=True`. Removing that
> flag makes the migration fail with `errno 150`.

---

## 4. Backup

```bat
scripts\backup.bat
```

```bash
./scripts/backup.sh
```

Both call `scripts/backup.py`, which writes to `backups/`:

```
backups/vmh_hms_20261020-210545.sql     # mysqldump (single transaction)
backups/storage_20261020-210545.zip      # uploaded reports
```

The connection details are read from `backend/.env` (`DATABASE_URL`), so the
backup always targets the same database the app uses. `mysqldump` is located
on `PATH` or in `C:\xampp\mysql\bin`.

---

## 5. Restore

> Restoring **replaces** the current contents of the database. Take a fresh
> backup first if you are unsure.

**Step 1 — restore the database dump**

```bat
:: create the target database (if it does not exist)
C:\xampp\mysql\bin\mysql.exe -u root -e "CREATE DATABASE IF NOT EXISTS vmh_hms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

:: restore
C:\xampp\mysql\bin\mysql.exe -u root vmh_hms < backups\vmh_hms_20261020-210545.sql
```

macOS / Linux:

```bash
mysql -u root -e "CREATE DATABASE IF NOT EXISTS vmh_hms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root vmh_hms < backups/vmh_hms_20261020-210545.sql
```

**Step 2 — restore the uploaded files**

```bat
powershell -NoProfile -Command "Expand-Archive -Path 'backups\storage_20261020-210545.zip' -DestinationPath 'storage\uploads' -Force"
```

```bash
unzip -o backups/storage_20261020-210545.zip -d storage/uploads
```

**Step 3 — verify**

```bash
cd backend
.venv/Scripts/python -m alembic current     # should show the latest revision
.venv/Scripts/python -m pytest tests/ -q    # should pass
```

**Step 4 — restart the app**

```bat
scripts\dev.bat
```

### Restore checklist

- [ ] Database dump replayed without errors
- [ ] `alembic current` shows the expected revision
- [ ] `pytest` passes
- [ ] Uploaded reports open in the UI
- [ ] A demo user can log in

---

## 6. Tests

```bash
cd backend
.venv/Scripts/python -m pytest tests/ -q          # backend
cd ../frontend
npm run typecheck                                 # frontend types
```

The backend suite runs against the local MySQL database.

---

## 7. Chatbot — Hospital Assistant

The chatbot is a **rule-based hospital assistant** that runs entirely locally with no LLM, Ollama, or external AI dependencies.

### How it works

The chatbot uses keyword matching and predefined response templates to help patients with:

- Appointment assistance (booking, available slots, doctor specializations)
- Assigned nurse information (name, assignment status, care instructions)
- Prescription and medicine status
- Hospital navigation and general services

The chatbot is **patient-only**: Admins, Doctors, Nurses, and Pharmacists receive a 403 Forbidden response.

### Starting the chatbot

The chatbot is included by default - no additional setup required:

```bash
# No Ollama installation needed
scripts\setup.bat
scripts\dev.bat
```

### Access control

- **Patient**: Allowed (200)
- **Admin, Doctor, Nurse, Pharmacy**: 403 Forbidden
- **Unauthenticated**: 401 Unauthorized

The chatbot enforces this via the `require_patient` dependency in `backend/app/routers/chatbot.py`.

### Health check

Visit `GET /api/v1/health/llm` to confirm the chatbot is operational:
```json
{
  "available": true,
  "driver": "rule_based",
  "model": "hospital-assistant"
}
```

---

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `Can't connect to MySQL` | Start MySQL in XAMPP; check `DATABASE_URL` in `backend/.env` |
| `errno 150 Foreign key constraint is incorrectly formed` | `departments.head_doctor_id` lost its `use_alter=True` — restore it |
| `Access denied for user 'root'` | Check the credentials in `DATABASE_URL` |
| Port 8000 / 5174 already in use | Stop the other process, or change the port in `scripts/dev.*` |
| `ModuleNotFoundError` | Run `scripts/setup.bat` (creates the venv and installs packages) |
| Duplicate public IDs | Do not replace the atomic upsert in `app/core/ids.py` — see `docs/ERD.md` §6 |
| Chatbot offline | Start `ollama serve`; the knowledge-base fallback still works |
