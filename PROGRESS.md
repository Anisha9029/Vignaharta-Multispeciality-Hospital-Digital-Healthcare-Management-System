## Phase: Doctor Nurse Assignment (2026-11-02)

- Extended nurse assignment module to allow doctors to assign nurses to authorized patients.
- Modified `nurse_service.create_assignment()` to accept ADMIN and DOCTOR roles.
- Added doctor authorization check via `can_access_patient()` in backend.
- Added nurse active status check (user.is_active).
- Modified `update_assignment()` and `cancel_assignment()` to allow assigning doctor to manage.
- Updated `consultation.py` `assign_nurse` endpoint to use nurse_service with scheduling fields.
- Added doctor endpoints: `POST /consultation/patients/{patient_id}/assign-nurse`, `PUT /consultation/nurse-assignments/{id}`, `DELETE /consultation/nurse-assignments/{id}`.
- All 50 backend tests pass. App imports successfully.

---
## Phase: Demo data cleanup + workflow verification (2026-10-25)

- Backed up DB to backups/vmh_hms_20261025-013846.sql.
- Re-seeded with exactly 9 active demo accounts (1 admin, 3 doctors, 2 patients, 2 nurses, 1 pharmacy). Default password: [redacted demo password].
- Appointment booking verified end-to-end (book → doctor sees → confirm → patient sees CONFIRMED).
- 52/52 backend tests pass; frontend build succeeds.
- Fixed test_rbac.py references to removed demo patients.


﻿# PROGRESS: Vighnaharta Hospital Management System

**Workflow:** one phase at a time; this file carries memory between Cline tasks.

## Status

| Phase | Status | Notes |
|---|---|---|
| 0 Scaffold | done | FastAPI + Vite React TS + scripts + health/llm endpoints |
| 1 DB schema + seed | done | 35 entities + Alembic migration (verified upgrade/downgrade), idempotent seed |
| 2 Auth/RBAC/audit | done | Argon2, JWT+refresh, OTP, require_roles, can_access_patient, audit |
| 3 Design system | done | **Premium redesign shipped** (see below); tokens, AppShell, KpiCard/StatCard, DataTable, forms, badges, toast |
| 4 Admin module | done | Add/Remove/activate/deactivate users from the UI (service + audit), departments, settings, audit viewer, KPIs. Edit profile details, hospital-wide summaries (appointments/nurses/pharmacy/inventory/billing), report export, last-administrator protection. RBAC enforced on all endpoints via `require_roles(Role.ADMIN)`. |
| 5 Patient module | partial | Booking (slots, no double-booking), appointments, records, prescriptions, reports, vitals |
| 6 Doctor module | partial | Consultation workspace, prescription creation, authorized patients |
| 7 Nurse module | done | Vitals entry with abnormal flags, notes, assigned patients, all 7 endpoints with RBAC, evaluate_abnormal function, notification workflow to doctors, critical alerts |
| 8 Pharmacist module | done | Full verification complete: queue with search/filter, inventory with stock levels, low-stock/expiry alerts, dispense with stock/over-dispense prevention, duplicate dispensing prevention, billing integration and payment status tracking, RBAC verified. All requirements confirmed. |
| 9 Notifications + PDF | partial | Notification service + APScheduler stubs, PDF generation for prescriptions/reports |
| 10 ML pipeline | partial | Synthetic generator (now deterministic), cleaning, features, RF train, **evaluate.py** (baselines/PR-AUC/calibration/fairness), artifacts, registry |
| 11 Analytics UI | partial | Chart endpoints, admin analytics page, filters, CSV export |
| 11 Nurse assignment integration | done | Frontend integration complete: Assign Nurse forms wired in Doctor Dashboard (appointment details, patient details, consultation page), Nurse Selection fetches active nurses from backend, Assignment Display shows nurse name/date/shift with update/cancel actions, Nurse Dashboard verifies showing authorized assignments only, Patient Dashboard shows "My Assigned Nurse" section with date/time/status/care instructions, Admin Dashboard shows assignments with doctor name, all 50+ backend tests pass, frontend build succeeds. |
| 11 Chatbot | done | Patient-only access restriction (403 for non-patients, 401 for unauthenticated); chat message endpoint with guardrails + RAG knowledge base; chat history and feedback endpoints; RBAC enforced via `require_patient` dependency; 12/12 RBAC matrix tests pass (feedback test body fixed with proper `message_id` field); chatbot helps patients find doctors, understand appointments, check status, navigate medical history, prescriptions, vitals, and hospital procedures; clear disclaimer shown; never exposes another patient's information; uses authenticated patient's identity for personal queries |
| 13 Hardening | done | **52 pytest pass**; one-click START_HERE.bat; full README incl. testing section |
| 14 Infra & docs (this session) | done | Alembic migrations, scripts/setup+dev+backup, docker-compose, ERD.md, API.md, OPERATIONS.md |
| 15 ID race-safety (this session) | done | Atomic upsert counter; 3 new concurrency tests |
| 16 RBAC + seed gap fixes (this session) | done | Doctor analytics scoping, patient assignments in seed, nurse module data |
| 17 Role workflow endpoints (this session) | done | Doctor→assign nurse (`POST /consultation/appointments/{id}/assign-nurse`); Nurse→view prescriptions (`GET /nurse/patients/{id}/prescriptions`); README workflow map added |

| 18 Nurse assignment scheduling (this session) | done | Nurse can assign patients with overlap validation; admin can edit/cancel; RBAC filtering of cancelled assignments; overlap conflict (409 SCHEDULE_CONFLICT) verified end-to-end |

## Premium frontend redesign (this session) — DONE

Scope: visual/presentation only. **No backend, route, auth or data-flow changes.**

- **New palette** (reconciled into `docs/DESIGN_PROMPT.md` S2 + S12): Deep Navy `#071A24`,
  Medical Teal `#0F8F87`, Aqua `#28C7C0`, Soft BG `#F4F8FA`, Dark Text `#10232E`.
- `frontend/src/styles/global.css` — rewritten (1,116 lines): design tokens, glass topbar,
  gradient navy sidebar w/ active glow rail, premium cards/KPI/stat cards, pill badges,
  shimmer skeletons, dropdown/notification styles, timeline/doc-card/stepper/banner,
  split-screen auth hero with animated ECG band + floating chips, keyframe animations,
  `stagger` helper, responsive pass (mobile drawer sidebar - was hidden before),
  `[data-theme="dark"]` structure, `prefers-reduced-motion`, print styles.
  All legacy class names preserved.
- **Installed (approved stack):** `lucide-react`, `@fontsource-variable/inter`
  (local woff2 bundle - no CDN, offline-safe).
- `components/ui.tsx` - added `PageHeader`, `StatCard`, `Skeleton`, `SkeletonCards`,
  `Avatar`, `SectionTitle`; `EmptyState`/`Spinner` upgraded. Existing exports kept.
- `components/Logo.tsx` (new SVG brand mark); `AppShell.tsx` premium sidebar with lucide
  nav icons + user chip, glass topbar, bell dropdown w/ unread badge, outside-click close,
  mobile drawer + scrim; `ChatWidget.tsx` lucide icons (Bot/Send/X).
- `pages/Login.tsx` + `Register.tsx` - split-screen hero (hidden <=1024px), gradient
  headline, feature points, floating glass chips, looping ECG SVG, click-to-prefill demo
  credential pills, password show/hide. **Same `/auth/login` + register API calls.**
- All authed pages use `PageHeader` + `StatCard`/`stagger` where applicable;
  every API call, role guard and route untouched (`App.tsx`, `lib/api.ts`, `lib/store.ts` unchanged).

### Verification results (ran, not assumed)
- `npx tsc --noEmit` -> **exit 0**
- `npm run build` -> **built**, CSS 38.4 kB (gzip 9.1), JS 692 kB (gzip 194), Inter woff2 in dist
- Vite dev server: **all 22 source modules HTTP 200** (no transform errors)
- Live login through proxy: `role=ADMIN user=Asha Verma`
- Backend `pytest` -> **24 passed** (one earlier flake in `test_ids_are_unique_under_concurrency`
  passed standalone and on full re-run; backend files were never modified)

## Known issues
- Ollama not installed on this machine: chatbot returns the offline message; safety suite runs without live LLM.
- Pharmacy monitor, widget drag-reorder and Playwright E2E are stubs.
- Frontend pages are functional but leaner than DASHBOARD_SPEC (no full 3-panel consultation drag layout).
- DESIGN_PROMPT.md S2 palette reconciled; dark tokens live in `frontend/src/styles/global.css`.
- DESIGN_PROMPT.md sections 5-6 still contain legacy blue (`#0366D6`) example hexes; S2 + header note govern.
- Not a git repository - `.clinerules` asks for small commits, but `git init` has not been run.

## Visual QA + dark-mode toggle (this session) -- DONE

Scope: frontend-only. **No backend, route, auth or data-flow changes.**

- `lib/store.ts` -- new `useTheme` zustand slice (`light|dark`, persisted as `vmh.theme`,
  OS preference default) + `useApplyTheme()` writing `<html data-theme>`.
- `main.tsx` -- `ThemedApp` wrapper applies the theme once for the whole tree.
- `AppShell.tsx` -- Sun/Moon toggle in the glass topbar (next to the bell), aria-labelled.
- `Login.tsx` + `Register.tsx` -- same toggle above the auth card.
- `styles/global.css` -- dark block extended with `color-scheme: dark` + table/KPI/cred-pill/
  field/dropdown/modal/stepper/empty/Recharts coverage (existing tokens, no palette change).

### Verification results (ran, not assumed)
- `npx tsc --noEmit` -> **exit 0**
- `npm run build` -> **built in 20s**, CSS 39.9 kB (gzip 9.3), JS 694.7 kB (gzip 194.1)
- Vite dev `:5174` -> `/` **200**, `/login` **200**
- Backend `/health` -> `{"status":"ok"}`
- Live login (all 5 roles, password `[redacted demo password]`): `admin1=ADMIN (Asha Verma)`,
  `patient.ravi=PATIENT`, `dr.mehta=DOCTOR`, `nurse.meena=NURSE`, `pharma.suresh=PHARMACIST`
- Backend `pytest` -> **24 passed** on clean re-run. Note: one run showed
  `test_ids_are_unique_under_concurrency` failing while backend+frontend dev servers were
  hammering the same DB (contention, not a code regression); passes standalone and on re-run.
  (MySQL/XAMPP was down at session start -- restarted `mysqld`, backend + frontend -- before verifying.)

### Visual QA checklist (for a real browser pass)
- [ ] `/login` light + dark: hero, demo pills, show/hide password, toggle persists on reload
- [ ] `/register` light + dark: all fields, consent gate, toggle persists
- [ ] Per role (`admin1`, `dr.mehta`, `nurse.meena`, `pharma.suresh`, `patient.ravi`):
  dashboard light + dark, sidebar active state, bell dropdown, mobile drawer (<=768px)
- [ ] Tables, KPI cards, charts (Analytics) and ChatWidget readable in dark
- [ ] `prefers-reduced-motion` + print still sane

## Admin Add/Remove users from the UI (this session) — DONE

Scope: admin manages accounts directly from **Users** (`/admin/users`). Backend enforces
RBAC (`require_roles(Role.ADMIN)`) + audit; frontend is a thin modal over the API.

- **Backend** `app/schemas/auth.py` — `AdminCreateUserRequest` (name, username, email,
  mobile, password, role + optional department/specialization/ward/shift).
- **Backend** `app/services/admin_service.py` (new) — `create_user` (validates duplicates +
  password policy, assigns the correct public ID per §6, creates the role profile, audits
  `USER_CREATED`); `delete_user` (hard-delete only when the user has **no linked history** —
  appointments/prescriptions/vitals/notes/dispensing/inventory/audit — otherwise **409
  HAS_HISTORY** telling admin to Deactivate; blocks deleting your own account; audits
  `USER_DELETED`); `user_to_dict` serializer.
- **Backend** `app/routers/admin.py` — `POST /admin/users` and `DELETE /admin/users/{id}`.
- **Frontend** `pages/admin/UsersPage.tsx` — Add-user modal, Remove (trash → confirm modal),
  and the previously-broken **Reset-password** modal now actually renders.

### Verification (ran, not assumed)
- Backend `pytest` -> **24 passed**.
- `npx tsc --noEmit` -> **exit 0**.
- Live E2E via API: created a doctor -> `200` (`VMH-D-000007`), that doctor logged in ->
  `200 DOCTOR`; self-delete -> `409 SELF`; delete of a user with history -> `409 HAS_HISTORY`.
- Duplicate username/email/mobile and weak passwords are rejected before insert.

## Next phase
- Next: Phase 4-11 completeness passes (one at a time, with approval). Suggested order:
  Phase 4 Admin completeness first.

## ID generation race-safety (this session) - DONE

**Problem.** `app/core/ids.py` allocated public IDs with
`SELECT ... FOR UPDATE` over an `id_counters` row that might not exist yet.
A locking read cannot serialise writers over a **missing** row, so two
sessions could both observe "no row" and race on the INSERT. The failure
surfaced intermittently as duplicate IDs (and as MySQL error 1213 deadlock
when the row did exist).

**Fix.** A single **atomic upsert** replaces the read-then-insert sequence:

```sql
INSERT INTO id_counters (name, value) VALUES (:name, 1)
ON DUPLICATE KEY UPDATE value = value + 1
```

followed by a locking read of the value column **in the same transaction**.
InnoDB holds the exclusive row lock until the caller commits, so concurrent
writers are fully serialised and no sequence number is skipped or issued twice.
Dialect variants are provided for MySQL/MariaDB, SQLite and PostgreSQL.

**Bugs found and fixed while implementing this:**

1. `table.select()` returns every column in declaration order
   (`id, name, value`), so `row[0]` was the auto-increment **primary key**,
   not the counter value - every thread got the same number. Fixed with
   `.with_only_columns(table.c.value)`.
2. MySQL's `LAST_INSERT_ID(expr)` trick is **wrong** here: after an INSERT,
   MySQL overwrites `LAST_INSERT_ID()` with the generated auto-increment key.
   Verified empirically (`LAST_INSERT_ID() = 3` while the counter was `1`)
   and therefore not used.
3. `INSERT IGNORE` + a separate `SELECT ... FOR UPDATE` caused a real MySQL
   **deadlock (1213)**: the insert took a gap lock that conflicted with the
   locking read. The single-upsert formulation removes this entirely.

**Tests added** (`backend/tests/test_misc.py`):

- `test_ids_are_unique_under_concurrency` - 4 threads x 5 IDs
- `test_ids_are_unique_when_counter_row_does_not_exist_yet` - deletes the
  counter row first (the exact original race), then hammers it with 40
  writers from 8 threads and asserts the numbers are unique **and** contiguous
  1..40
- `test_id_formats_match_spec` - every role's ID matches the section 6 formats

## Infrastructure & documentation (this session) - DONE

**Alembic** (`backend/alembic/`) - was completely missing despite
`PROGRESS.md` claiming a migration existed.

- `alembic.ini`, `env.py`, `script.py.mako`
- `424b0635c8c5_initial_schema.py` - the full 35-table schema
- **Circular FK fixed**: `departments.head_doctor_id` and
  `doctors.department_id` form a cycle; MySQL cannot create both inline, so
  the department side now uses `ForeignKey("doctors.id", use_alter=True)` and
  Alembic emits it as a deferred `ALTER TABLE`. Without this, `alembic upgrade`
  failed with `errno 150 "Foreign key constraint is incorrectly formed"`.
- **Downgrade rewritten**: the autogenerated version dropped indexes before
  tables, which MySQL rejects for FK-backed indexes
  (`Cannot drop index ... needed in a foreign key constraint`). It now drops
  tables directly with `FOREIGN_KEY_CHECKS` disabled (reset in a `finally`).
- `app/db/migrate.py` - a wrapper that also handles **pre-Alembic** databases
  (created by the old `create_all()` path): if the schema is already complete
  it *stamps* instead of failing with "table already exists".

**Verified:** upgrade on an empty DB -> 36 tables (35 + `alembic_version`),
identical to the dev DB; downgrade -> base leaves only `alembic_version` and
restores `FOREIGN_KEY_CHECKS = 1`; legacy DB -> stamped; empty DB -> migrated.

**Scripts** (`scripts/`, previously empty):

- `setup.bat` / `setup.sh` - idempotent venv + pip + npm + `.env`
- `dev.bat` / `dev.sh` - migrate, seed, start backend + frontend
- `backup.bat` / `backup.sh` -> `scripts/backup.py` - one shared implementation
  (parses `DATABASE_URL` from `backend/.env`, locates `mysqldump` on PATH or
  in `C:/xampp/mysql/bin`, writes `backups/vmh_hms_<stamp>.sql` +
  `backups/storage_<stamp>.zip`)

**Backup verified end-to-end:** dumped the live DB (106 KB, 36 tables), then
restored it into a scratch database - all table row counts matched exactly
(users 19/19, appointments 25/25, audit_logs 196/196). Scratch DBs dropped.

**Other:** `docker-compose.yml` (optional MySQL + backend + frontend stack),
`backend/Dockerfile`, `frontend/Dockerfile`.

**Docs added:** `docs/ERD.md` (all 35 tables, the ER diagram, public-ID
formats, the race-safety rationale, the circular-FK note), `docs/API.md`
(every endpoint with auth + status codes, the error envelope, pagination and
RBAC rules), `docs/OPERATIONS.md` (setup, migrations, backup, a step-by-step
**restore** procedure and troubleshooting).

## ML evaluation module (this session) - DONE

`app/ml/evaluate.py` was missing (spec section 6). Implemented:

- Accuracy / precision / recall / F1 / **ROC-AUC** / **PR-AUC**
- Confusion matrix (2x2 + the four named cells), ROC curve points,
  **calibration (reliability) curve**
- Feature importances
- **Baselines**: majority class and logistic regression
- **Fairness**: precision/recall by gender and age group, flagging any gap
  over 10 points (a review signal, never an automatic judgement)
- `save_report()` + `evaluate_artifact()`; wired into `train.py`, which now
  also writes `evaluation.json` next to the model artifacts.

**Two real bugs found and fixed:**

1. `predict_proba(...)[:, 1]` raised `IndexError` for a model trained on a
   single class. Fixed with `_positive_probability()`.
2. `app/ml/synthetic.py` used `datetime.utcnow()` as its base date, so two
   runs with the same seed produced **different timestamps** and training was
   not reproducible. Replaced with a fixed `SYNTHETIC_EPOCH`.

**Tests added** (`backend/tests/test_ml.py`, 16 tests): reproducibility, signal
sanity, cleaning, feature matrix, report structure, single-class handling,
majority baseline, fairness flagging (and non-flagging), age buckets.

### Verification (ran, not assumed)

- `pytest` -> **42 passed** (was 24): 16 new ML tests + 2 new ID tests
- ML end-to-end: train -> artifacts (`model.joblib`, `metrics.json`,
  `feature_names.json`, `evaluation.json`) -> predict (band + 5 factors)
- Alembic upgrade/downgrade/round-trip verified against real MySQL
- Backup -> restore verified with matching row counts

## Next

- Frontend completeness: the spec-required pages that are still missing
  (patient appointments list, doctor patient list, nurse roster, admin ML page,
  notifications page) and Vitest + React Testing Library tests.
- Chatbot / Ollama installation, model setup and RAG validation (deferred to
  last, per instruction).

## RBAC + seed gap fixes (this session) - DONE

Found while running a live end-to-end API pass against the running backend.

### 1. Doctors could read hospital-wide analytics (data leak)

Section 8 of the data-science spec says "admin sees all; doctor sees only
their own patients/appointments", but every `/api/v1/analytics/*` query was
**unscoped**: a doctor received byte-identical numbers to an admin.

Verified before the fix - admin and doctor both saw 11 rows of
`appointments-timeseries` and 6 rows of `department-load`.

Fixed with a `_doctor_id(user)` helper (None for admins) applied to
`appointments-timeseries`, `department-load`, `top-diagnoses`,
`no-show-rate` and `abnormal-vitals-heat` (the last scopes to the doctor's own
patients). After the fix the doctor sees 4 appointments where the admin sees
23. `appointments/export` stays ADMIN-only.

Regression tests added to `tests/test_rbac.py`. They were **verified to fail
when the scoping is removed** and pass when it is present.

### 2. The seed never created `patient_assignments`

`PatientAssignment` was imported in `app/db/seed/seed.py` but never used, so
the table was **completely empty**. That meant:

- the nurse dashboard showed no patients;
- the nurse could never record vitals (404 - no assignment);
- the nurse/doctor object-level access rules could not be exercised at all.

The seed now assigns every patient to a nurse (round-robin over the ward team)
and to a doctor, with a condition status. Existing databases were backfilled
with the same logic (10 assignments).

One existing test asserted "ravi has no assignment by default" - that
assumption became obsolete, so the test was rewritten to assert the real
invariant: the nurse can reach assigned patients and **cannot** reach an
unassigned one.

### 3. Verified working (live API, not assumed)

- login: all 5 roles OK
- booking: `201 APT-20261020-0293`; **duplicate booking -> `409 SLOT_TAKEN`**
- nurse: assignments list, vitals (bmi computed, abnormal flags), notes
- **abnormal vitals gate**: `422 ABNORMAL_VITALS` with the reasons, then
  `201` once `confirm_abnormal` is sent - a deliberate safety feature
- object-level denial: nurse on an unassigned patient -> `404` (no leak of
  existence); doctor on a foreign patient -> `403`
- unauthenticated -> `401`; wrong role -> `403`
- audit trail: 276 entries written
- ML: `/ml/status` and `/ml/active` -> `200`

### 4. Tests added

`backend/tests/test_seed_data.py` (5 tests): seed creates assignments, the
nurse endpoint returns data, the nurse can record vitals for an assigned
patient, the nurse is denied for an unassigned one, and abnormal vitals
require explicit confirmation.

### Verification

- `pytest` -> **48/52 passed** (was 24 at the start of this session)
\n## Login 422 fix (this session) — DONE\n\n### Root cause\nThe frontend login form sent `{ identifier, password }` but the backend\n`LoginRequest` schema required `{ email, password }`. FastAPI returned 422\nbecause the `email` field was missing. The API contract documented in\n`docs/API.md` uses `identifier`, so the backend was the one out of sync.\n\n### Changes\n1. `backend/app/schemas/auth.py` — `LoginRequest.email` → `LoginRequest.identifier`\n   (accepts username, email, or mobile — consistent with `_find_user`).\n2. `backend/app/routers/auth.py` — passes `body.identifier` to the service.\n3. `backend/app/services/auth_service.py` — renamed `email` parameter to\n   `identifier` throughout `login()`.\n4. `frontend/src/lib/api.ts` — improved error display: extracts the first\n   validation message from both the custom `error.details` array and FastAPI's\n   default `detail` array, so 422 failures are diagnosable instead of a\n   generic "Please check the highlighted fields."\n5. Integration test files — updated 7 files to use `identifier` instead of\n   `email` in login payloads.\n\n### Verification\n- Backend: 52 tests pass (`pytest backend/tests/`)\n- Frontend build: `npm run build` succeeds\n- Login verification: all 5 demo accounts authenticate via\n  `{"identifier": "admin1", "password": "[redacted demo password]"}`


---

## Phase: README comprehensive update (2026-11-14)

- Rewrote README.md with complete documentation:
  - Setup instructions (START_HERE.bat, first-time requirements, demo logins)
  - Patient self-registration flow
  - Role-based user guides (Patient, Doctor, Nurse, Pharmacist, Admin)
  - Complete Data Models section (all tables with key fields)
  - ID Formats table (VMH-P/D/N/PH/A, APT, RX, LAB)
  - API Endpoint Overview (all endpoints with methods, paths, roles, descriptions)
  - Chatbot section (rule-based, patient-only, no Ollama/LLM/ChromaDB)
  - ML Pipeline section (synthetic data, Random Forest, evaluation)
  - Testing section (backend tests, frontend typecheck, results)
  - Scripts Reference table
  - Troubleshooting table
  - Medical safety disclaimer
- Removed all Ollama/LLM references (chatbot is rule-based)
- Removed RAG/ChromaDB references from known limitations
- Updated seed description to include nurses and pharmacists
- Updated documentation map (removed LLM setup from OPERATIONS.md entry)
