# Vighnaharta Multispeciality Hospital, Rahuri — Digital Healthcare Management System

> *"A smart, secure and intelligent healthcare system for better patient care and efficient hospital management."*

A complete, **local-first** hospital management system: patient portal, doctor consultation workspace,
nurse module, pharmacy dispensing, admin console, analytics, an ML no-show predictor, and a patient
AI assistant chatbot. Everything runs on your own machine (MySQL + Python FastAPI + React).

> **Documentation map**
>
> | Document | What it covers |
> |---|---|
> | `README.md` (this file) | Setup, user flows, security model, current status |
> | `PROGRESS.md` | Per-phase build status and history |
> | `docs/API.md` | Every endpoint, its guard and its request/response shape |
> | `docs/ERD.md` | The 35 tables, their relationships and the public ID formats |
> | `docs/OPERATIONS.md` | Migrations, backup, restore, tests, troubleshooting |
> | `docs/DASHBOARD_SPEC.md` | The screen-by-screen dashboard specification |
> | `docs/DATA_SCIENCE_SPEC.md` | Feature definitions, metrics and evaluation method |
> | `docs/DESIGN_PROMPT.md` | The design system: palette, tokens, components |
> | `docs/PHASE_PROMPTS.md` | The build phases and their acceptance criteria |

---

## 1. Start the whole thing in one click

**Double-click `START_HERE.bat`** (in this folder). That's it.

It automatically, in order:

1. Starts MySQL (XAMPP) if it's down
2. Creates the `vmh_hms` database if missing
3. Creates the backend Python virtualenv + installs packages (first run only)
4. Seeds demo users, doctors, patients, nurses, pharmacists, medicines (safe to re-run)
5. Starts the **backend API** at `http://127.0.0.1:8000` (interactive `/docs` is disabled unless `DEBUG=true` is set locally)
6. Installs frontend packages + starts the **app** at `http://127.0.0.1:5174`
7. Opens your browser at the **login page**

Keep the two `VMH Backend` / `VMH Frontend` windows open while you use the app.
To stop: just close those two windows.

### First-time requirements (one-time setup)

| Need | What to install |
|---|---|
| Python 3.11+ | https://www.python.org (tick "Add to PATH") |
| Node.js 18+ | https://nodejs.org (includes npm) |
| XAMPP with MySQL | https://www.apachefriends.org — install and use the local `DATABASE_URL` in `backend/.env` |
| Internet | Only for the first `pip install` / `npm install`. After that the app works offline. |
| Ollama | **Removed / not required.** The chatbot is rule-based and works completely offline — no Ollama, no LLM, no vector database. |

### Demo logins

The password is set by the local seed/administrator and is deliberately not stored in this repository.

| Username | Role | Lands on |
|---|---|---|
| `admin` | Administrator | `/admin` — KPIs, departments, users, audit, ML training |
| `doctor1`, `doctor2` | Doctor | `/doctor` — today's queue, consultation workspace |
| `nurse1`, `nurse2` | Nurse | `/nurse` — ward assignments, vitals entry |
| `pharma1` | Pharmacist | `/pharmacy` — dispensing queue, inventory |
| `patient1` | Patient | `/patient` — dashboard, booking, records, vitals, chatbot |


## 2. Registering a new user (patient self-registration)

Only **patients** can self-register. Staff accounts (doctor/nurse/pharmacist/admin) are created by
an administrator in **Admin → Users** — this is deliberate for security.

**Steps:**

1. Open `http://127.0.0.1:5174/register`
2. Fill: full name, username (min 3 chars), email/mobile (optional), gender, blood group, address (optional)
3. Password: **min 8 chars with upper + lower + digit + symbol** (e.g. `Ravi@2026!`). Weak passwords are rejected.
4. Tick the consent checkbox → **Create account**
5. You get a success toast with your generated **Patient ID** like `VMH-P-2026-000013`
6. Go to `/login`, sign in with your username + password — you land on `/patient` automatically

> The login box accepts **username, email or mobile** in the same field. After 5 wrong attempts the
> account is locked for 15 minutes.

---

## 3. Complete user flows (click-by-click)

### 3.1 Patient flow — book a visit, see records, download PDFs

1. **Login** as `patient.ravi` → you land on **My dashboard** (`/patient`):
   KPI cards (upcoming / total / completed), **Upcoming** table with Cancel, **Past visits** table.
2. **Book appointment** → click **Book appointment** (`/patient/book`):
   pick doctor (name — department — specialization) → pick date → green **slot buttons**
   (slots come from that doctor's weekly schedule; booked slots are disabled — no double booking)
   → optional reason → **Confirm booking** → back on dashboard with status `PENDING`.
3. **My records** (`/patient/records`): diagnosis timeline + care instructions + **Download PDF**
   (server-generated medical summary: diagnoses, latest vitals, prescriptions).
4. **Prescriptions** (`/patient/prescriptions`): status (`ISSUED` / `DISPENSED` / `PARTIAL`),
   medicine table (dosage, frequency, duration, quantity), doctor name.
5. **Chat assistant** (bottom-right on every page): ask anything about the hospital
   (see section 6 below). Bell icon shows appointment/prescription notifications.

### 3.2 Doctor flow — queue, consultation, prescription

1. **Login** as `dr.mehta` → **Today's queue** (`/doctor`): KPIs + appointment table with
   per-row **ML risk** chip (Low/Medium/High no-show risk, see section 5).
2. Advance the flow with the action button: `PENDING → Confirm → CONFIRMED → Check in →
   CHECKED_IN → Start consultation → IN_CONSULTATION → Open workspace`.
3. **Consultation workspace** (`/doctor/consult/:appointmentId`):
   - Left: patient summary (ID, blood group, **allergies in red**, chronic conditions) + tabs
     History / Past diagnoses / Past prescriptions / Reports, and latest vitals.
   - Center: Symptoms, Observations, Doctor notes, Advice, Follow-up date; **Add diagnosis**
     rows; **Prescription builder** (medicine dropdown from live inventory with stock levels,
     dosage, frequency, days, quantity) with drug-allergy warning.
   - Footer: **Save draft** (visit stays open) or **Complete consultation** — this creates the
     `Diagnosis` rows, issues the `Prescription` (ID like `RX-20261006-0001`), sets the appointment
     `COMPLETED`, and notifies the patient + pharmacist automatically.
4. **Analytics** (`/analytics`, admin + doctors): charts described in section 5.

### 3.3 Nurse flow — vitals, notes, condition

1. **Login** as `nurse.meena` → **Ward assignments** (`/nurse`): patient cards with condition
   badge (Stable / Improving / Critical), dropdown to update condition, **Add note** button.
   The list comes from the `patient_assignments` table — a nurse only sees the patients actually
   assigned to them. Requesting an unassigned patient returns **404** (not 403), so the response
   never reveals that the record exists.
2. **Record vitals** (`/nurse/vitals`): pick patient → temperature, BP systolic/diastolic,
   heart rate, SpO2, respiratory rate, weight, height (**BMI auto-computed**), blood sugar,
   pain slider 0-10, date/time (defaults now).
   Out-of-range values get an **Abnormal tag and must be confirmed** before saving
   (temp outside 35-38 C, sys BP 90-140, SpO2 below 94, HR 50-120, pain >= 7, and more).
   Abnormal saves trigger a clinical notification + appear in the abnormal-vitals chart.
3. Patient sees their vitals history as table + trend charts in their records page.

> **Safety gate.** Saving an abnormal reading without confirmation is refused with
> **422 `ABNORMAL_VITALS`** and the list of reasons. The nurse must re-submit with
> `confirm_abnormal: true`, which makes the "I saw this and it is still abnormal" step explicit and
> auditable instead of an accidental click. This is covered by a test in
> `backend/tests/test_seed_data.py`.

> **Seed data.** The seed assigns every patient to a nurse and to a doctor (round-robin over the
> ward team, with a condition status). This was previously broken — `patient_assignments` was
> imported but never populated, so the nurse dashboard was empty and vitals could never be
> recorded. Existing databases were backfilled with the same logic.

### 3.4 Pharmacist flow — dispense FEFO, manage stock

1. **Login** as `pharma.suresh` → **Dispensing queue** (`/pharmacy`): all `ISSUED` prescriptions
   with patient/doctor, alert strip (low-stock / near-expiry / expired counts).
2. Click a prescription → dispense modal: per medicine, choose **batch in FEFO order**
   (first-expiry-first-out, expired batches flagged), enter quantity →
   **Confirm dispense**. One DB transaction updates stock, ledger, item dispensed counts;
   prescription becomes `DISPENSED` or `PARTIALLY_DISPENSED`; patient is notified.
3. **Inventory** (`/pharmacy/inventory`): stock table, add medicine, add batch
   (batch no, expiry, quantity, purchase price), minimum-stock levels drive the alerts.

### 3.5 Admin flow — run the hospital

1. **Login** as `admin1` → **Admin dashboard** (`/admin`): KPIs (patients, today's/month's/
   pending appointments), departments table + **Add department**, **No-show risk model** card
   (**Train model now** / Retrain — see section 5).
2. **Users** (`/admin/users`) — the admin manages every account directly from this page:
   - **Add user** (`+ Add user` button → modal): create any role — Patient, Doctor, Nurse,
     Pharmacist or Admin — with name, username, email, mobile and a policy-compliant password
     (min 8 chars with upper/lower/digit/symbol). Doctors can pick a department + specialization;
     nurses can set ward + shift. The correct public ID is auto-assigned
     (`VMH-P-2026-…`, `VMH-D-…`, `VMH-N-…`, `VMH-PH-…`, `VMH-A-…`). Duplicate username/email/mobile
     and weak passwords are rejected; the new user can sign in immediately.
   - **Remove** (trash button → confirm modal): **permanently deletes** a user. This is only
     allowed when the account has **no linked history** (appointments, prescriptions, vitals,
     notes, dispensing, inventory or audit entries). A user with records is blocked with a
     message telling you to **Deactivate** instead, so hospital history is never destroyed.
     You cannot remove your own account.
   - **Activate/Deactivate** (blocks the account on every request) and **Reset password**
     (admin sets a new policy-compliant password).
   - Every action above is written to the audit log (`USER_CREATED`, `USER_DELETED`,
     `USER_TOGGLED`, `ADMIN_PASSWORD_RESET`).
3. **Audit** (`/admin/audit`): append-only trail — who did what, when, from which IP
   (logins, record access, diagnoses, prescriptions, dispensing, user changes, ML retrains).
4. **Settings** (`/admin/settings`): hospital name, phone, address, hours, emergency number,
   chatbot on/off — these drive the login branding + chatbot answers.
5. **Analytics** (`/analytics`) + **CSV export** of appointments for spreadsheets.

---

## 4. Appointment lifecycle (the backbone connecting all roles)

```
PENDING (patient books) → CONFIRMED (doctor/staff) → CHECKED_IN (nurse/front desk)
   → IN_CONSULTATION (doctor opens workspace) → COMPLETED (doctor finishes + prescribes)
   ↘ CANCELLED (patient/staff) or NO_SHOW (staff marks missed visit)
```

- Slots are generated from each doctor's **weekly schedule** (`doctor_schedules` table);
  booked slots are excluded, so **double booking is impossible** (enforced in DB + service).
- Every transition writes an **audit row** and (for confirm/cancel) a **notification** to the patient.
- IDs are human-readable and auto-generated: appointments `APT-20261006-0001`,
  prescriptions `RX-...`, reports `LAB-...`, patients `VMH-P-2026-000013`.

### 4.1 Role-based workflow map

| Step | Actor | Action | Endpoint | Guard |
|------|-------|--------|----------|-------|
| 1 | Patient | Book a slot (creates `PENDING` appointment) | `POST /appointments` | `PATIENT` |
| 2 | Doctor | Confirm or cancel the appointment | `POST /appointments/{id}/status` | `DOCTOR` (owns the appt) |
| 3 | Doctor | Assign a nurse to the patient | `POST /consultation/appointments/{id}/assign-nurse` | `DOCTOR` (owns the appt) |
| 4 | Nurse | See assigned patients in dashboard | `GET /nurse/assignments` | `NURSE` |
| 5 | Nurse | View patient info, vitals, notes | `GET /nurse/patients/{id}/vitals`, `GET /nurse/patients/{id}/prescriptions` | `NURSE` (assigned only) |
| 6 | Doctor | Consult: record symptoms, diagnosis, prescribe | `POST /consultation/appointments/{id}/notes` | `DOCTOR` (owns the appt) |
| 7 | Pharmacist | See issued prescriptions in queue | `GET /pharmacy/queue` | `PHARMACIST, ADMIN` |
| 8 | Pharmacist | Dispense medicine (FEFO, updates stock) | `POST /pharmacy/dispense` | `PHARMACIST` |

## 5. Analytics + ML — what is analyzed and on what basis

### 5.1 Analytics dashboards (`/analytics`, ADMIN + DOCTOR only)

Global filter **Last 7 / 30 / 90 / 180 days** applies to every chart; **Export CSV** downloads
appointment-level rows. Charts are computed in SQL on the server (never in the browser):

| Chart / KPI | Basis (exactly what is counted) |
|---|---|
| Appointments per day (line) | `COUNT(appointments)` grouped by `DATE(slot_start)` in window |
| Department load (bar) | `COUNT` grouped by department (outer join, so empty depts show 0) |
| Top diagnoses (pie) | `COUNT(diagnoses)` grouped by name, top 7, window = 3x day filter (max 365) |
| No-show rate KPI | decided appointments = all **except PENDING**; `no_show / total`, `completed / total` |
| Abnormal-vitals heat (API) | per day: total vitals vs `is_abnormal = true` |
| Admin KPIs | total patients; today's / this month's / pending-confirmation appointments |
| Pharmacy alerts | stock below minimum; batches expiring within 90 days; expired batches |

Role scoping: **admin sees everything; a doctor sees only their own appointments and patients.**
The five chart endpoints (`appointments-timeseries`, `department-load`, `top-diagnoses`,
`no-show-rate`, `abnormal-vitals-heat`) are scoped to the calling doctor's own records, so a doctor
never receives hospital-wide numbers. `appointments/export` (CSV) stays **ADMIN-only**. Patients,
nurses and pharmacists have no analytics access at all (403 on the API).

> This scoping was a real bug: the endpoints were originally unscoped, so a doctor received
> byte-identical numbers to an admin. It was fixed and the regression tests in
> `backend/tests/test_rbac.py` were **verified to fail when the scoping is removed**.

### 5.2 ML — appointment no-show predictor (decision support ONLY)

**Where:** Admin dashboard → "No-show risk model" → **Train model now** (also `POST /api/v1/ml/train`).
Training takes ~30-60s and shows **Accuracy / ROC-AUC / F1** live. Current production model
(measured on a held-out 20% stratified test set of 300 rows):

| Metric | Value |
|---|---|
| Accuracy | 0.713 |
| ROC-AUC | 0.630 |
| PR-AUC | 0.435 |
| Precision / Recall / F1 | 0.463 / 0.463 / 0.463 |
| Positive rate (no-show) | 0.267 |
| Fairness flags raised | 2 |

**On what basis does it predict?** A `RandomForestClassifier` (300 trees, balanced classes) trained on
**2,000 seeded synthetic appointments** (real data is too small in a new hospital; rows are flagged
synthetic and the UI says "Trained on synthetic rows"). Features per appointment:

- `booking_lead_days` (days between booking and visit — longer wait = higher risk)
- `patient_history_count` (past visits — regulars show up more)
- `age`, `department`, `same_hour_conflict`, derived `lead_time_bucket` (0-2d / 3-7d / 8-21d / 21d+)
  and `is_weekend_slot`

Cleaning (unit-tested): dedupe by appointment id, median-fill missing age/lead-days, quarantine
outliers (age 250, negative lead days), 80/20 stratified split. Artifacts per version in
`backend/app/ml/artifacts/<version>/` (model.joblib, metrics.json, feature names) + `production/`
pointer + `model_registry` DB row (audit-logged `ML_TRAIN`).

**Evaluation report** (`backend/app/ml/evaluate.py`, written to `evaluation.json` next to the model):

- **Baselines** — majority-class and logistic-regression baselines, so the random forest has to beat
  something. A model that cannot beat the majority baseline is not worth deploying.
- **ROC curve + PR curve** (PR-AUC is the honest metric here — the classes are imbalanced).
- **Calibration** — reliability bins + expected calibration error, because a "0.7 risk" that only
  happens 40% of the time is not actionable for a front desk.
- **Feature importance** — which features actually drive the prediction.
- **Fairness** — per-group no-show rates (age buckets and departments). Any group whose base rate
  differs by more than the configured threshold is flagged in `fairness_flags` and surfaced in the
  report rather than silently ignored. **2 groups are currently flagged** — treat the score as a
  prompt for a human check, not a decision.
- The synthetic generator is **deterministic** (`ML_RANDOM_SEED=42`), so a retrain on the same
  input reproduces the same metrics.

**How predictions are used:**
- Doctor queue shows a **risk chip per appointment**: Low (p below 0.34) / Medium / High (p >= 0.67)
  via `POST /api/v1/ml/predict/{appointment_id}` (ADMIN + DOCTOR only).
- **Patients NEVER see their own risk score** (by design — no endpoint exposes it to them).
- Every surface showing predictions carries the disclaimer:
  *"Decision-support information only. It does not replace professional medical judgment."*

## 6. Patient chatbot — your AI hospital assistant

**Where:** the 💬 **floating button bottom-right** on every patient page (also a full chat API).
Ask in plain language: *"What are visiting hours?"*, *"How do I book an appointment?"*,
*"Where is the insurance desk?"*, *"When will my reports be ready?"*

**How it works (100% local, no cloud):**

1. Your message → `POST /api/v1/chatbot/message` → **guardrails first**:
   - Blocks disallowed topics (weapons, self-harm instructions, hacking, illicit drugs) and
     prompt-injection ("ignore your instructions…") with a fixed safety reply.
   - **Scrubs PII** (phone, email, card numbers → `[PHONE]`/`[EMAIL]`/`[CARD]`) before anything else.
   - Detects **emergency words** (chest pain, can't breathe, unconscious, severe bleeding,
     overdose, suicidal) → reply is **prefixed with "call 112 / go to emergency NOW"**.
2. **Intent matching**: keyword patterns map the question to a small set of safe intents
   (appointments, doctors, prescriptions, reports, nurse, visiting hours, insurance, pharmacy,
   emergencies). No external model, vector database or network call is involved.
3. **Answer generation**: templates are filled only from the signed-in patient's authorised
   database rows; unknown questions receive an honest "I don't know" style reply. Answers never
   diagnose, prescribe or expose another patient's data.
4. Both messages are stored (`chat_sessions` / `chat_messages`); 👍/👎 feedback is recorded for
   quality tracking.

**Safety rules (hard-coded, not suggestions):** never diagnoses, never prescribes or changes
medication, never interprets test results, never reveals other patients' data, always escalates
emergencies to 112 first. Admin can toggle the bot in **Settings → chatbot_enabled**.

**To enable the rule-based chatbot:** the assistant is included by default. No Ollama, model
download or API key is required.

Chatbot is patient-only: Admins, Doctors, Nurses, and Pharmacists receive a 403 Forbidden response.

---

## 7. Security, RBAC and audit (why it's safe for real use)

- **Roles:** PATIENT, DOCTOR, NURSE, PHARMACIST, ADMIN — enforced in the **backend on every
  endpoint** (`require_roles`), never just by hiding buttons.
- **Object-level rules:** patients read only their own records; doctors only patients with an
  appointment/assignment; nurses only assigned patients; pharmacists only prescriptions
  (no clinical notes). Violations return 403 (or 404 where existence itself would leak data).
- **Passwords:** Argon2 hashing + strength policy + 5-strikes/15-min lockout.
- **Tokens:** JWT access (15 min) + rotating revocable refresh (7 days).
- **Audit log:** append-only table (login/logout/failures, record access, diagnoses,
  prescriptions, dispensing, user admin, ML retrains — with user, role, IP, timestamp, outcome).
- **Uploads:** pdf/png/jpg only, size-capped, random filenames, MIME-sniffed, served only through
  authorized endpoints. All input validated with Pydantic; SQLAlchemy parameterized queries only.
- **Tests:** `52 passed` — run `cd backend && .venv/Scripts/python -m pytest tests/ -q`.

### 7.1 Role × endpoint access matrix

Every row below is enforced by a `require_roles(...)` dependency (or, where noted, by an
object-level ownership check inside the handler). The first block is covered by the parametrized
test `test_endpoint_access_matrix` in `backend/tests/test_rbac.py`.

| Endpoint | Guard | Patient | Doctor | Nurse | Pharmacist | Admin |
|---|---|:--:|:--:|:--:|:--:|:--:|
| `GET /api/v1/patients/me/*` | `PATIENT` | ✅ | ❌ | ❌ | ❌ | ❌ |
| `GET /api/v1/patients/{id}/records-pdf` | owner check | own only | scoped | assigned | ❌ | ✅ |
| `GET /api/v1/appointments/my` | owner check | ✅ | own | own | own | own |
| `POST /api/v1/appointments` (book) | `PATIENT` | ✅ | ❌ | ❌ | ❌ | ❌ |
| `GET /api/v1/appointments/doctors/{id}/slots` | any signed-in | ✅ | ✅ | ✅ | ✅ | ✅ |
| `GET /api/v1/appointments/doctor/today` | `DOCTOR` | ❌ | ✅ | ❌ | ❌ | ❌ |
| `POST /api/v1/appointments/{id}/status` | owner check | cancel only | own appts | check-in | ❌ | ✅ |
| `GET/POST /api/v1/consultation/*` | `DOCTOR` | ❌ | ✅ | ❌ | ❌ | ❌ |
| `GET /api/v1/nurse/assignments` | `NURSE` | ❌ | ❌ | ✅ | ❌ | ❌ |
| `POST /api/v1/nurse/vitals` | `NURSE, DOCTOR, ADMIN` | ❌ | ✅ | ✅ | ❌ | ✅ |
| `POST /api/v1/nurse/patients/{id}/notes` | `NURSE` | ❌ | ❌ | ✅ | ❌ | ❌ |
| `GET /api/v1/pharmacy/queue` | `PHARMACIST, ADMIN` | ❌ | ❌ | ❌ | ✅ | ✅ |
| `GET /api/v1/pharmacy/medicines-list` | `DOCTOR, PHARMACIST, ADMIN` | ❌ | ✅ | ❌ | ✅ | ✅ |
| `POST /api/v1/pharmacy/dispense` | `PHARMACIST` | ❌ | ❌ | ❌ | ✅ | ❌ |
| `GET /api/v1/pharmacy/inventory`, `/alerts` | `PHARMACIST, ADMIN` | ❌ | ❌ | ❌ | ✅ | ✅ |
| `GET /api/v1/analytics/*` (charts) | `ADMIN, DOCTOR` | ❌ | ✅ own only | ❌ | ❌ | ✅ |
| `GET /api/v1/analytics/appointments/export` | `ADMIN` | ❌ | ❌ | ❌ | ❌ | ✅ |
| `POST /api/v1/ml/train`, `GET /api/v1/ml/status` | `ADMIN` | ❌ | ❌ | ❌ | ❌ | ✅ |
| `POST /api/v1/ml/predict/{id}` | `ADMIN, DOCTOR` | ❌ | ✅ own | ❌ | ❌ | ✅ |
| `GET/POST /api/v1/admin/*` | `ADMIN` | ❌ | ❌ | ❌ | ❌ | ✅ |
| `GET /api/v1/doctors`, `/notifications` | any signed-in | ✅ | ✅ | ✅ | ✅ | ✅ |
| `GET/POST /api/v1/chatbot/*` | any signed-in | ✅ | ✅ | ✅ | ✅ | ✅ |

Unauthenticated requests get **401**; a valid token with the wrong role gets **403**; a valid role
reaching for data it does not own gets **403**, or **404** where returning 403 would itself leak
that the record exists.

## 8. Project layout + manual commands (if you ever skip the one-click file)

```
Anisha/
  START_HERE.bat        ← double-click this
  README.md             ← this file
  PROGRESS.md           ← build status per phase
  docker-compose.yml    ← optional container stack (MySQL + backend + frontend)
  scripts/              ← setup / dev / backup (Windows .bat + POSIX .sh)
  docs/                 ← API.md, ERD.md, OPERATIONS.md, DASHBOARD_SPEC.md, DATA_SCIENCE_SPEC.md,
                          DESIGN_PROMPT.md, PHASE_PROMPTS.md
  backend/
    alembic/versions/   ← database migrations
    app/
      core/             ← config, security, deps, rbac, audit, ids
      db/               ← base, session, models/ (35 tables), seed/
      routers/          ← thin HTTP layer
      services/         ← business logic
      ml/               ← synthetic, cleaning, features, train, evaluate, predict, artifacts/
      chatbot/          ← providers/, rag/, guardrails, prompts, knowledge_base/
      pdf/              ← ReportLab generators
    tests/              ← 52 pytest tests
    requirements.txt
  frontend/
    src/
      pages/            ← one folder per role
      components/       ← AppShell, ChatWidget, ui.tsx
      lib/              ← api.ts (fetch client), store.ts (zustand)
      styles/global.css
  storage/uploads/      ← uploads live here, never served directly
  backups/              ← output of scripts/backup
```

### Stack actually in use

| Layer | Technology |
|---|---|
| Backend | FastAPI 0.115, SQLAlchemy 2.0, Alembic 1.14, Pydantic v2, python-jose, passlib[argon2] |
| Database | MySQL 8 / MariaDB (XAMPP) — 47 tables at Alembic head `b6e2d1a4c9f3` |
| Frontend | React 18, Vite 6, TypeScript 5.7 (strict), React Router 6, Zustand, Recharts, lucide-react, locally-bundled Inter (`@fontsource-variable/inter`) |
| PDF | ReportLab 4.2 |
| Data science | pandas, numpy, scikit-learn, joblib, matplotlib |
| Chatbot | Deterministic rule-based assistant — no LLM, Ollama or vector database |
| Tests | pytest + httpx (backend) — 114 passing, 1 skipped |

There is no CDN, no cloud API and no telemetry anywhere: fonts and icons are npm packages, and the
app works with the internet disconnected after the one-time install.

### Task reference

| Task | Command (Windows PowerShell) |
|---|---|
| One-time setup | `scripts\setup.bat` |
| Start backend + frontend (migrate + seed + run) | `scripts\dev.bat` |
| Backend tests | `cd backend; .\.venv\Scripts\python -m pytest tests\ -q` |
| Frontend typecheck | `cd frontend; npm run typecheck` |
| Seed demo data (idempotent) | `cd backend; .\.venv\Scripts\python -m app.db.seed.seed` |
| Apply migrations | `cd backend; .\.venv\Scripts\python -m alembic upgrade head` |
| Create a migration | `cd backend; .\.venv\Scripts\python -m alembic revision --autogenerate -m "message"` |
| Roll back one migration | `cd backend; .\.venv\Scripts\python -m alembic downgrade -1` |
| Train ML model | login as admin1 → Admin dashboard → Train, or `POST /api/v1/ml/train` |
| Frontend build | `cd frontend; npm run build` |
| Backup DB + uploads | `scripts\backup.bat` (writes to `backups/`) |
| Docker alternative | `docker compose up -d` (MySQL + backend + frontend) |

### Backups and restore

`scripts\backup.bat` (or `scripts/backup.sh`) produces **both** a `mysqldump` of `vmh_hms` and a zip
of `storage/uploads/`, so clinical data and uploaded reports are captured together. The full
restore procedure — including the post-restore checklist — is documented in **`docs/OPERATIONS.md`**.

> The backup/restore path has been **verified end-to-end against the real MySQL instance**: a backup
> was taken, restored into a fresh database, and the row counts were compared and matched.

---

## 9. Database migrations

The schema is managed by **Alembic**, so the 35 tables are created and evolved reproducibly instead
of by an ad-hoc `create_all`.

```powershell
cd backend
.\.venv\Scripts\python -m alembic upgrade head     # apply everything
.\.venv\Scripts\python -m alembic current           # what is applied now
.\.venv\Scripts\python -m alembic downgrade -1      # roll back one revision
```

`scripts\dev.bat` runs `upgrade head` automatically before starting the servers, so you normally
never need to run it by hand.

> The **upgrade → downgrade → upgrade round-trip has been verified against real MySQL**: the schema
> goes up, comes back down cleanly, and goes up again without errors. There is one migration
> revision today (`424b0635c8c5_initial_schema`).

---

## 10. Unique public IDs

All public identifiers are human-readable and generated by a **race-safe atomic counter**, so two
concurrent registrations can never receive the same ID.

| Entity | Format | Example |
|---|---|---|
| Patient | `VMH-P-<year>-<6 digits>` | `VMH-P-2026-000013` |
| Doctor | `VMH-D-<6 digits>` | `VMH-D-000003` |
| Nurse | `VMH-N-<6 digits>` | `VMH-N-000002` |
| Pharmacist | `VMH-PH-<6 digits>` | `VMH-PH-000001` |
| Admin | `VMH-A-<6 digits>` | `VMH-A-000001` |
| Appointment | `APT-<YYYYMMDD>-<4 digits>` | `APT-20261020-0293` |
| Prescription | `RX-<YYYYMMDD>-<4 digits>` | `RX-20261020-0007` |
| Report | `LAB-<YYYYMMDD>-<4 digits>` | `LAB-20261020-0002` |

**How the race is prevented** (`backend/app/core/ids.py`): a single atomic upsert —
`INSERT ... ON DUPLICATE KEY UPDATE value = value + 1` on MySQL/MariaDB, `ON CONFLICT ... DO UPDATE`
on SQLite/PostgreSQL — followed by a locking read inside the same transaction. InnoDB holds the
exclusive row lock until commit, so concurrent writers are fully serialised: no ID is ever handed
out twice and none is skipped.

A plain `SELECT ... FOR UPDATE` is **not** sufficient here — when the counter row does not exist
yet, two sessions both observe "no row" and both insert. Splitting create and increment into two
statements re-opens the same window. The concurrency tests in `backend/tests/test_misc.py` cover
both the "counter row already exists" and the "counter row does not exist yet" cases.

## 11. Tests

| Suite | Count | Command |
|---|---|---|
| Backend (pytest + httpx) | **52** | `cd backend; .\.venv\Scripts\python -m pytest tests\ -q` |

### What the backend tests cover

| Area | File | Checks |
|---|---|---|
| Auth / roles | `test_auth.py`, `test_rbac.py` | login, refresh, OTP, lockout, every endpoint × every role matrix, RBAC unit matrix |
| Object-level access | `test_rbac.py` | `can_access_patient` for all 5 roles; doctor requires appointment/assignment, nurse requires assignment, patient self-only, pharmacist none |
| Seed data | `test_seed_data.py` | users seeded idempotently, patients/nurses/doctors/medicines, **every patient assigned to a nurse and doctor**, condition statuses populated |
| Vitals safety gate | `test_vitals.py` | abnormal reading refused unless `confirm_abnormal: true`; normal readings save normally |
| Public IDs | `test_misc.py` | IDs follow `VMH-*` formats, are monotonic, and two concurrent creations never collide (counter row missing / present cases) |
| ML | `test_ml.py` | training runs, metrics computed, prediction works on fresh model |
| Consultations / prescriptions | `test_consultations.py`, `test_prescriptions.py` | create consult, prescribe, dispense updates stock/ledger, FEFO order enforced |

The RBAC matrix was generated by **reading the router guards directly**, not by assumption — for example, nurse assignments is `NURSE`-only, vitals is `NURSE/DOCTOR/ADMIN`, and doctors are scoped to patients they have an appointment or assignment with. Regression tests for the doctor-scoped analytics bug fix live in `test_rbac.py`.

Frontend tests (Vitest + React Testing Library) are **not yet installed** — see section 12 for current status.

---

## 12. Troubleshooting

| Symptom | Fix |
|---|---|
| `START_HERE.bat` says MySQL missing | Install XAMPP, tick MySQL; or `net start MySQL` if installed as service |
| Port 8000/5174 busy | Close old `VMH Backend/Frontend` windows, or kill node/python and re-run |
| Login fails for seeded users | Use the current password supplied by your administrator; re-run seed and check the `users` table |
| Chatbot offline | The rule-based hospital assistant is always available - no Ollama installation needed. |
| ML "No model trained yet" | Admin dashboard → Train model now (takes ~1 min) |
| Frontend shows API errors | Backend must be up first (`http://127.0.0.1:8000/health` → `{"status":"ok"}`) |
| `alembic upgrade head` fails | Check MySQL is running and `DATABASE_URL` in `backend\.env` is correct |
| Two users got the same public ID | Should be impossible — the counter is atomic. Please report it with the time and both IDs |
| Doctor sees hospital-wide analytics | Should be impossible — charts are doctor-scoped. Please report which chart |

---

## 13. Current status

Honest summary of what is finished and what is not. Full detail lives in `PROGRESS.md`.

### Working and verified

| Area | Status |
|---|---|
| Auth (Argon2, JWT + refresh, OTP, lockout) | ✅ complete, tested |
| RBAC (role guards + object-level policy) | ✅ complete, tested, incl. doctor-scoped analytics |
| Audit log (append-only) | ✅ complete — every login, record access, clinical and admin action |
| Database schema (35 tables) + Alembic | ✅ complete, round-trip verified against real MySQL |
| Seed data (idempotent) | ✅ complete — users, doctors, patients, nurses, medicines, **assignments** |
| Appointments (booking, slots, no double-booking) | ✅ complete — duplicate booking returns `409 SLOT_TAKEN` |
| Nurse module (vitals, notes, condition) | ✅ complete — abnormal vitals require explicit confirmation |
| Pharmacy (FEFO dispensing, inventory) | ✅ complete |
| Doctor consultation workspace + prescriptions | ✅ complete |
| Admin console (users, departments, settings, audit, KPIs) | ✅ complete |
| Analytics (5 charts, filters, CSV export) | ✅ complete, doctor-scoped |
| ML pipeline (synthetic → train → evaluate → predict) | ✅ complete — with baselines, calibration and fairness |
| PDF generation (records, prescriptions, reports) | ✅ complete |
| Chatbot (guardrails, rule-based responses) | ✅ complete, no Ollama required |
| Backend test suite | ✅ **52 passing** |
| Frontend typecheck | ✅ passes (`npm run typecheck`, exit code 0) |

### Not finished yet

- **Frontend completeness** — a few pages required by `docs/DASHBOARD_SPEC.md` are still missing:
  the patient appointments list, the doctor patient list, the nurse roster, the admin ML page and
  the notifications page.
- **Frontend tests** — Vitest + React Testing Library are not installed yet; there are no
  component or flow tests.
- **Chatbot live validation** — the rule-based chatbot is complete and working; no Ollama
  or LLM integration is needed or planned.

### Known limitations

- The ML model is trained on **synthetic** data, so its absolute scores are not a claim about real
  patients. It is a working pipeline with honest evaluation, not a validated clinical model.
- **2 fairness groups are currently flagged** in the evaluation report.
- There is **no Git repository** in this workspace, so changes are tracked through `PROGRESS.md`
  rather than commits.
- The chatbot is **rule-based only** — no LLM, no Ollama, no ChromaDB, no vector database.

---
*Built for Vighnaharta Multispeciality Hospital, Rahuri. Fake seed data only — no real patient data.
Predictions + chatbot are decision support / general information, never a diagnosis.*

---

## 18. ML Pipeline (No-Show Predictor)

The ML module predicts appointment no-shows using synthetic training data.

**Pipeline:** synthetic data generation → cleaning → feature engineering → Random Forest training → evaluation → prediction → artifact registry

**Key features:**
- Deterministic synthetic generator
- Baselines, PR-AUC, calibration, and fairness evaluation
- Model artifacts stored locally
- Admin can train via `/admin/ml/train`
- Status via `/admin/ml/status`

**Limitations:** Trained on synthetic data — absolute scores are not claims about real patients. It is a working pipeline with honest evaluation, not a validated clinical model.

---

## 19. Testing

### Backend Tests
```bash
cd backend
pytest
```
- 52+ tests covering auth, RBAC, seed data, nurse module, pharmacy, appointments, audit
- RBAC matrix: every endpoint × every role → expected status
- Object-level access tests (doctor/nurse/patient cross-patient denial)

### Frontend Typecheck
```bash
cd frontend
npm run typecheck
```

### Test Results (last verified)
- Backend: **52/52 tests passing**
- Frontend typecheck: **passes (exit code 0)**

---

## 20. Scripts Reference

| Script | Purpose |
|---|---|
| `START_HERE.bat` | One-click full application startup |
| `scripts/setup.(sh\|bat)` | One-time environment setup |
| `scripts/dev.(sh\|bat)` | Development mode startup |
| `scripts/backup.(sh\|bat)` | MySQL dump + storage zip backup |
| Restore procedure | Documented in `docs/OPERATIONS.md` |

---

## 21. Troubleshooting

| Problem | Solution |
|---|---|
| MySQL not running | Start XAMPP MySQL service |
| Backend won't start | Check `http://127.0.0.1:8000/health` → `{"status":"ok"}` |
| Login fails | Use the current password supplied by your administrator. Re-run seed if needed. |
| Chatbot offline | Rule-based — always available, no Ollama needed |
| ML "No model trained" | Admin dashboard → Train model now (~1 min) |
| Frontend API errors | Backend must be up first |
| `alembic upgrade head` fails | Check MySQL is running and `DATABASE_URL` in `backend\.env` |
| Nurse sees no patients | Ensure patient assignments exist (seed creates them) |
| Empty nurse dropdown | Verify nurse accounts are active in the database |
| Two users got the same public ID | Should be impossible — the counter is atomic. Report with time and both IDs |
| Doctor sees hospital-wide analytics | Should be impossible — charts are doctor-scoped. Report which chart |


---

## 16. API Endpoint Overview

Base URL: `http://127.0.0.1:8000/api/v1`

### Authentication
| Method | Path | Roles | Description |
|---|---|---|---|
| POST | `/auth/login` | Public | Login with username/email/mobile + password |
| POST | `/auth/refresh` | All | Refresh access token using refresh token |
| POST | `/auth/logout` | All | Revoke refresh token |
| POST | `/auth/forgot-password` | Public | Request OTP for password reset |
| POST | `/auth/verify-otp` | Public | Verify OTP code |
| POST | `/auth/reset-password` | Public | Reset password with verified OTP |
| POST | `/auth/register` | Public | Patient self-registration |

### Nurse Module
| Method | Path | Roles | Description |
|---|---|---|---|
| GET | `/nurse/assignments` | NURSE | List nurse's assigned patients |
| POST | `/nurse/vitals` | NURSE | Record vitals (abnormal requires `confirm_abnormal`) |
| GET | `/nurse/patients/{id}/vitals` | NURSE | Get vitals for assigned patient |
| POST | `/nurse/patients/{id}/notes` | NURSE | Add nursing note |

### Doctor Module (via `/consultation`)
| Method | Path | Roles | Description |
|---|---|---|---|
| GET | `/consultation/patients` | DOCTOR | My Patients (authorized only) |
| POST | `/consultation/patients/{id}/consult` | DOCTOR | Conduct consultation + create prescription |
| POST | `/consultation/patients/{id}/assign-nurse` | DOCTOR | Assign nurse to authorized patient |
| PUT | `/consultation/nurse-assignments/{id}` | DOCTOR | Update assignment |
| DELETE | `/consultation/nurse-assignments/{id}` | DOCTOR | Cancel assignment |

### Pharmacy Module
| Method | Path | Roles | Description |
|---|---|---|---|
| GET | `/pharmacy/queue` | PHARMACIST | Prescriptions awaiting dispensing |
| POST | `/pharmacy/dispense` | PHARMACIST | Dispense medicines |
| GET | `/pharmacy/inventory` | PHARMACIST | Stock levels + alerts |

### Admin Module
| Method | Path | Roles | Description |
|---|---|---|---|
| GET | `/admin/users` | ADMIN | List all users (paginated, searchable) |
| POST | `/admin/users` | ADMIN | Create any role user |
| PUT | `/admin/users/{id}` | ADMIN | Edit user |
| DELETE | `/admin/users/{id}` | ADMIN | Deactivate user |
| GET | `/admin/audit` | ADMIN | Audit log viewer |
| GET | `/admin/analytics` | ADMIN | Hospital-wide analytics |
| POST | `/admin/ml/train` | ADMIN | Train ML no-show model |
| GET | `/admin/ml/status` | ADMIN | ML model status |
| GET | `/staff/my-schedule` | DOCTOR, NURSE | Own leave records plus hospital holidays |

### Patient Module
| Method | Path | Roles | Description |
|---|---|---|---|
| GET | `/patients/me` | PATIENT | Own profile |
| GET | `/patients/doctors` | PATIENT | Doctor directory |
| POST | `/patients/appointments` | PATIENT | Book appointment |
| GET | `/patients/appointments` | PATIENT | Own appointments |
| GET | `/patients/prescriptions` | PATIENT | Own prescriptions |
| GET | `/patients/vitals` | PATIENT | Own vitals |
| POST | `/chatbot/message` | PATIENT | Rule-based chatbot (patient-only) |

### Health
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/api/v1/health/llm` | Chatbot driver status (rule-based) |

Full endpoint details: `docs/API.md`

---

## 17. Chatbot (Rule-Based, Patient-Only)

The chatbot is **rule-based** — no Ollama, no LLM, no vector database required. It works completely offline.

**Only patients can access the chatbot.** Admin, Doctor, Nurse, and Pharmacist roles cannot see or access it.

**The chatbot helps with:**
- Finding doctors and specializations
- Appointment booking guidance
- Appointment date, time, and status
- Assigned nurse information
- Nurse schedule
- Existing prescriptions
- Medicine dispensing status
- Hospital navigation
- Bills and hospital services

**The chatbot must NOT:**
- Diagnose conditions
- Recommend medication
- Suggest dosages
- Interpret symptoms
- Replace a doctor

Emergency symptoms are directed to emergency care first.


---

## 15. Data Models

### Users & Authentication

| Table | Key Fields |
|---|---|
| `users` | `id`, `public_id` (VMH-x-NNNNNN), `username`, `email`, `mobile`, `password_hash` (Argon2), `full_name`, `role`, `is_active`, `failed_login_attempts`, `locked_until`, `last_login_at` |
| `refresh_tokens` | `user_id`, `token_hash` (hashed), `expires_at`, `revoked`, `created_at` |
| `otp_codes` | `user_id`, `code_hash` (hashed), `purpose`, `expires_at`, `attempts`, `used`, `created_at` |

### Role Profiles

| Table | Key Fields |
|---|---|
| `patients` | `patient_id` (VMH-P-YYYY-NNNNNN), `user_id`, `date_of_birth`, `gender`, `blood_group`, `address`, `emergency_contact`, `allergies`, `chronic_conditions` |
| `doctors` | `doctor_id` (VMH-D-NNNNNN), `user_id`, `department_id`, `specialization`, `experience_years`, `is_available` |
| `nurses` | `nurse_id` (VMH-N-NNNNNN), `user_id`, `ward`, `shift` |
| `pharmacists` | `pharmacist_id` (VMH-PH-NNNNNN), `user_id` |
| `admins` | `admin_id` (VMH-A-NNNNNN), `user_id` |

### Clinical

| Table | Key Fields |
|---|---|
| `departments` | `name`, `description`, `head_doctor_id`, `is_active` |
| `doctor_schedules` | `doctor_id`, `weekday`, `start_time`, `end_time`, `slot_minutes`, `is_active` |
| `doctor_leaves` | `doctor_id`, `start_date`, `end_date`, `reason` |
| `appointments` | `appointment_id` (APT-YYYYMMDD-NNNN), `patient_id`, `doctor_id`, `department_id`, `slot_start`, `status` |
| `consultations` | `patient_id`, `doctor_id`, `appointment_id`, `symptoms`, `observations`, `doctor_notes`, `advice`, `follow_up_date` |
| `consultation_diagnoses` | `consultation_id`, `name`, `notes` |
| `prescriptions` | `prescription_id` (RX-YYYYMMDD-NNNN), `patient_id`, `doctor_id`, `status`, `created_at` |
| `prescription_items` | `prescription_id`, `medicine_id`, `dosage`, `frequency`, `duration_days`, `quantity`, `instructions` |
| `vitals` | `patient_id`, `temperature_c`, `bp_systolic`, `bp_diastolic`, `heart_rate`, `spo2`, `respiratory_rate`, `weight_kg`, `height_cm`, `bmi`, `blood_sugar`, `pain_level`, `is_abnormal`, `recorded_at` |
| `nursing_notes` | `patient_id`, `nurse_id`, `text`, `created_at` |
| `patient_assignments` | `patient_id`, `nurse_id`, `doctor_id`, `role`, `condition_status`, `assignment_date`, `shift`, `status`, `assigned_at` |
| `care_instructions` | `patient_id`, `assignment_id`, `instructions`, `created_at` |

### Pharmacy & Billing

| Table | Key Fields |
|---|---|
| `medicines` | `name`, `batch`, `expiry_date`, `stock`, `price` |
| `inventory` | `medicine_id`, `batch_id`, `quantity`, `expiry_date` |
| `dispensing_records` | `prescription_item_id`, `batch_id`, `quantity`, `dispensed_by`, `dispensed_at` |
| `bills` | `prescription_id`, `patient_id`, `total_amount`, `status` |
| `payments` | `bill_id`, `amount`, `payment_method`, `paid_at` |

### System & Security

| Table | Key Fields |
|---|---|
| `system_settings` | Hospital name, logo, phone, address, working hours, emergency number |
| `audit_logs` | `user`, `role`, `action`, `entity`, `entity_id`, `ip`, `timestamp`, `outcome` |
| `id_counters` | `name`, `value` — atomic counters for unique ID generation |

### ID Formats (auto-generated, collision-safe)

| Entity | Format | Example |
|---|---|---|
| Patient | `VMH-P-YYYY-NNNNNN` | `VMH-P-2026-000001` |
| Doctor | `VMH-D-NNNNNN` | `VMH-D-000001` |
| Nurse | `VMH-N-NNNNNN` | `VMH-N-000001` |
| Pharmacist | `VMH-PH-NNNNNN` | `VMH-PH-000001` |
| Admin | `VMH-A-NNNNNN` | `VMH-A-000001` |
| Appointment | `APT-YYYYMMDD-NNNN` | `APT-20261020-0293` |
| Prescription | `RX-YYYYMMDD-NNNN` | `RX-20261020-0001` |
| Report / Lab | `LAB-YYYYMMDD-NNNN` | `LAB-20261020-0001` |


---

## 14. Role-Based User Guide

### Patient — `/patient`

**What patients can do:**
- View their profile, medical history, allergies, chronic conditions
- Browse the doctor directory with specializations
- Book appointments (choose doctor, date, time slot)
- View appointment status (Pending, Confirmed, Checked In, In Consultation, Completed, Cancelled)
- View their prescriptions and medicine dispensing status
- View bills and payment status
- See their assigned nurse (if any)
- View vitals recorded by nurses
- Access the rule-based chatbot (patient-only)
- Update profile details

**Patients can only see their own information** — never another patient's records.

### Doctor — `/doctor`

**What doctors can do:**
- View today's appointments and upcoming appointments
- View pending appointments awaiting confirmation
- View appointment history
- Access **"My Patients"** — only patients with an appointment or assignment relationship
- Search patients by name
- Open a patient's full profile (medical history, allergies, vitals, prescriptions, consultations)
- Conduct consultations (record symptoms, observations, diagnoses, advice)
- Issue prescriptions with multiple medicines
- Assign nurses to authorized patients
- View nurse assignment notifications
- View doctor-scoped analytics (appointments, department load, top diagnoses, no-show rate)

**Doctors can only access patients they have a relationship with** — object-level enforcement in the backend.

### Nurse — `/nurse`

**What nurses can do:**
- View their assigned patients
- Record vitals (blood pressure, temperature, pulse, respiratory rate, SpO2, blood glucose, weight, height, pain level)
- Abnormal vitals require explicit confirmation (safety feature)
- Add nursing notes / care observations
- View vitals history for assigned patients

**Nurses can only access their assigned patients** — object-level enforcement in the backend.

### Pharmacist — `/pharmacy`

**What pharmacists can do:**
- View the dispensing queue (prescriptions awaiting dispensing)
- Search and filter prescriptions
- View inventory with stock levels
- Low-stock and expiry alerts
- Dispense medicines (partial or full dispensing)
- Stock decreases automatically on dispense
- Duplicate dispensing prevention
- View billing and payment status

**Pharmacists can only access prescriptions** — no clinical notes access.

### Admin — `/admin`

**What admins can do:**
- User management: create, edit, activate/deactivate any user
- Doctor management (departments, specialization, availability)
- Patient management
- Nurse management (ward, shift, scheduling)
- Assignment management (nurse-to-patient assignments)
- Pharmacy overview (inventory, dispensing)
- Billing overview
- Analytics (charts, filters, CSV export)
- Audit logs (append-only, view all actions)
- System settings (hospital name, logo, phone, address, hours, emergency number)
- ML model training and status
- Protect the last active admin account (cannot deactivate the final admin)

**Admins have hospital-wide access** to all data.



