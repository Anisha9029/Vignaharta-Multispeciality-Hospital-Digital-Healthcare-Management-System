# Vighnaharta HMS — Complete Feature Audit

**Audit date:** 2026-11-30  
**Scope:** full recursive inspection of `V:\Anisha` (frontend, backend, models, migrations, seed, ML artifacts, tests, scripts, docs, live MySQL database).  
**Method:** static code review of every source file, live OpenAPI enumeration (113 operations), live MySQL inspection, backup/restore verification, and baseline test/build execution. No functionality is assumed from prior reports.

## Baseline evidence (verified before writing code)

| Check | Result |
|---|---|
| Backend suite (`python -m pytest -q`) | **71 passed, 1 skipped** (3 deprecation warnings) |
| Frontend typecheck + production build | `tsc --noEmit` clean; `vite build` succeeded (Vite large-chunk advisory only) |
| Alembic head (live DB) | `d4e6f8a2b901 (head)` |
| Live MySQL | MariaDB 10.4.32, `vmh_hms`, 42 tables, 7 active demo accounts (1/2/2/1/1) |
| Fresh backup | `backups/vmh_hms_20261130-180759.sql` (179,540 bytes); restored into scratch DB: 42 tables, users 7/7, appointments 14/14; scratch dropped |
| Running services during audit | backend `:8000` HTTP 200 `/health`; frontend `:5174` HTTP 200 |
| OpenAPI | 113 operations under `/api/v1` plus `/health` |
| Frontend tests | **none** (no test script, no Vitest/Jest/RTL dependency) |
| Excel dataset | **missing** (`ml/data/hospital_dataset.xlsx` does not exist) |

### Critical database migration drift

The live database works, but a database built **only** by `alembic upgrade head` would not match the models:

- Models define 41 tables; migrations create 38.
- Missing from migrations: `consultations`, `consultation_diagnoses`, `prescription_bills`.
- `nurse_schedules.break_start` / `break_end` exist in the model and live DB but not in migration `d4e6f8a2b901`.
- `app/db/migrate.py::schema_is_complete()` checks only table names, so an incomplete DB can be stamped as current.
- Required fix: one new additive Alembic migration; no destructive change, no data deletion.

---

## Status table — 15 requested features

| # | Feature | Original status | Evidence summary |
|---|---|---|---|
| 1 | Configurable LLM chatbot with rule-based fallback | **PARTIAL** | Deterministic rule engine, guardrails, sessions, feedback and patient RBAC exist. No `LLM_*` env config, no provider module implementation, history not used in replies, `prompts.py`/`rag/retrieval.py` dead code. |
| 2 | Real-time visualization (no mock chart data) | **COMPLETED (core) / PARTIAL (UI)** | All `/analytics/*` are real SQLAlchemy queries with doctor scoping. Charts are API-driven; missing per-chart empty states, CSV with auth, filters, refresh indicators. |
| 3 | Excel dataset + reproducible EDA | **MISSING** | No `.xlsx`/`.csv` dataset anywhere in the repo; no EDA script/report. Synthetic generator is reproducible. |
| 4 | Random Forest training & evaluation | **PARTIAL** | Real stratified RF, metrics, ROC/baselines/fairness, persisted artifacts. Preprocessing is ad-hoc `get_dummies` outside a Pipeline; cleaning skipped in training; no charts or PR curve points; measured holdout AUC 0.624 (majority baseline accuracy 0.7325). |
| 5 | New labelled data + conditional retraining (MIN_NEW_RECORDS=20) | **MISSING** | No threshold constant, no labelled-record counter, no background job, no promotion safety. `/ml/train` always regenerates 2,000 synthetic rows. |
| 6 | Doctor leave management | **PARTIAL** | Create/list/delete, overlap checks, leave blocks booking (tested). **No edit endpoint**, no `is_active`/`created_at` fields, no doctor-facing view, holidays absent. |
| 7 | Previous treatment history (chronological) | **PARTIAL** | `/consultation/.../summary` and patient records return real DB data. Not a single chronological merged timeline; billing and generated documents absent; vitals diastolic bug in doctor UI. |
| 8 | Patient medical reports & downloads | **MISSING** | `/patients/me/reports` returns metadata only; patient "Download PDF" is a `preventDefault()` toast; no authenticated file download endpoint. |
| 9 | Doctor report upload & download | **MISSING** | No `UploadFile`/`FormData`/file storage anywhere in backend or frontend. `medical_reports` table exists with 0 rows; no MIME/size/extension validation, no safe filenames. |
| 10 | Complete billing + PDF invoice/receipt | **PARTIAL** | One aggregate `prescription_bills.amount` (float), pay endpoint, basic status. No itemized lines, consultation/other charges, Decimal arithmetic, payment history, invoice/receipt PDF or patient access. |
| 11 | Patient improvement graphs | **MISSING** | Recharts used only on admin/doctor analytics page. Patient pages show tables only; no date filters/units/comparison/empty states. |
| 12 | Nurse care management | **PARTIAL** | Assignments, care instructions, notes table and API exist. `POST /nurse/patients/{id}/notes` calls a nonexistent service function (guaranteed 500); no nurse-side instruction status update, no care-history endpoint; vitals units incomplete. |
| 13 | Nurse vital entry | **COMPLETED (core)** | All required measurements, validation, abnormal confirmation gate, assignment authorization, history and doctor notifications exist and are tested. Thresholds are hardcoded; role gate on nurse routes is incomplete. |
| 14 | Doctor photo / information card | **MISSING** | `/doctors` returns profiles but no photo field; booking is a plain `<select>`; there is no `<img>` or doctor card in the frontend. |
| 15 | Staff account management | **PARTIAL** | Five roles, Argon2, JWT, inactive-login block, CRUD/toggle/reset, audit logs. Profile IDs use legacy `VMH-D-...` not `DOC-XXXX`; several defects (demo-only user list, case-sensitive username, missing uniqueness on edit, broken delete guard, no last-admin guard). |

### Additional requested work (not numbered above)

| Item | Status | Notes |
|---|---|---|
| Doctor shift management | **PARTIAL** | Working days, shifts, times, duration, breaks, capacity, validity, availability, overlap and midnight handling implemented and tested. **Holidays missing**; cross-midnight overlap check compares only identical weekdays. |
| Nurse shift management | **PARTIAL / BLOCKED on clean migration** | Full UI/API/service for shifts, leave, ward, workload, eligibility, overlap. Model columns missing from Alembic migration; no leave edit; overnight overlap gap. |
| Prescription PDF | **MISSING** | No prescription PDF generator or endpoint; only records PDF and ML PDF exist. |
| Pharmacy workflow | **COMPLETED (core)** | Queue auto-created on issue, FEFO split dispensing, batch locking, pharmacist identity, stock transactions, bill creation, patient notifications — tested end-to-end. |
| Security audit | **PARTIAL** | Argon2/JWT/RBAC/object-level checks, safe errors, security headers present. Debug=true + placeholder secret, OTP `dev_code` in debug, refresh-token ownership gaps, broken `can_access`, nurse role gate gaps, hardcoded demo credentials in docs/scripts. |
| Testing | **PARTIAL** | 71 backend tests pass; coverage gaps for reports, PDFs, ML API/retraining, frontend (zero tests), startup/migrations. |
| Startup / deployment | **PARTIAL** | `START_HERE.bat` works but uses port probing for duplicate detection, weak readiness checks, raw Alembic (bypasses stamp wrapper), and Vite dev server in Docker; CORS mismatch in compose. |
| Documentation | **PARTIAL** | Existing API/ERD/operations docs are partly stale. The five requested new documents did not exist before this audit. |

---

## Feature-by-feature detail

### 1 — Configurable LLM chatbot with rule-based fallback — PARTIAL

- **Implementation:** `backend/app/routers/chatbot.py` (7 deterministic intents, patient-only dependency, guardrails, real DB answers about the signed-in patient), `app/chatbot/guardrails.py`, `app/chatbot/prompts.py`, `app/chatbot/rag/retrieval.py`, `app/chatbot/rag/store/index.json`, `backend/app/db/models/system.py` (`chat_sessions`, `chat_messages`), `frontend/src/components/ChatWidget.tsx`.
- **Endpoints:** `POST /api/v1/chatbot/message`, `POST /api/v1/chatbot/feedback`, `GET /api/v1/chatbot/history`, `GET /api/v1/health/llm` (static stub).
- **Tables:** `chat_sessions`, `chat_messages`.
- **Tests:** RBAC matrix in `tests/test_rbac.py`; `test_chatbot.py` is a manual script, not pytest.
- **Missing:** `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`; modular provider with fallback; multi-turn history passed to the responder; health endpoint reflecting configuration.
- **Required modifications:** add settings fields (`.env.example` only, no secrets), provider interface + HTTP implementation + rule fallback, history-aware prompt assembly, keep guardrails mandatory on every response path, RBAC unchanged.
- **Verification criteria:** no key configured → deterministic fallback; configured provider failure → fallback; key never returned to frontend; cross-patient query denied; multi-turn context retained; no diagnosis/prescription/action without explicit confirmation.

### 2 — Real-time visualization — COMPLETED (core) / PARTIAL (UI)

- **Implementation:** `backend/app/routers/analytics.py` (all queries computed from MySQL), `_doctor_id()` scoping, `frontend/src/pages/analytics/AnalyticsPage.tsx` (Recharts), `AppShell.tsx` notification polling.
- **Endpoints:** `GET /analytics/appointments-timeseries`, `/department-load`, `/top-diagnoses`, `/no-show-rate`, `/abnormal-vitals-heat`, `GET /appointments/export` (admin only).
- **Tables:** `appointments`, `consultations`, `diagnoses`, `vitals`, `departments`.
- **Tests:** status/total assertions in `tests/test_acceptance.py`; RBAC scope regression tests in `tests/test_rbac.py`.
- **Missing:** per-chart empty/loading states, authenticated CSV download from UI (raw `<a>` anchor currently gets 401/403), department/status/date filter set, visible refresh control.
- **Required modifications:** use `download()` helper, add filters/refetch, add empty states; no server change needed for data correctness.
- **Verification criteria:** doctor and admin totals differ appropriately; CSV downloads with bearer token; charts change after new records; no hardcoded series.

### 3 — Excel dataset — MISSING

- **Implementation:** `backend/app/ml/synthetic.py` generates reproducible de-identified rows in memory only. No EDA script or report.
- **Files:** `app/ml/synthetic.py`, `app/ml/cleaning.py`, `app/ml/features.py`.
- **Tests:** reproducibility/signal tests in `tests/test_ml.py`.
- **Missing:** `ml/data/hospital_dataset.xlsx`, column dictionary with units, EDA script/report with dimensions, dtypes, missing values, duplicates, descriptive statistics, class balance, correlations, data-quality flags and visualizations.
- **Required modifications:** add generator that writes the workbook from the same seeded source; add `scripts/eda.py`; write `docs/ML_PIPELINE.md` data dictionary. No names/emails/phones in the workbook.
- **Verification criteria:** workbook opens with openpyxl/pandas; rerun produces identical data; EDA report generated from the workbook; PII columns absent.

### 4 — Random Forest training & evaluation — PARTIAL

- **Implementation:** `app/ml/train.py` (RF 300 trees, depth 10, balanced, seed), stratified 80/20 split, `app/ml/evaluate.py` (accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, ROC/calibration points, impurity importance, majority/logistic baselines, fairness), `app/ml/predict.py`, `app/ml/artifacts/production/*`, `app/routers/ml.py`.
- **Endpoints:** `POST /ml/train`, `GET /ml/status`, `GET /ml/active`, `GET /ml/evaluation`, `GET /ml/evaluation.csv`, `GET /ml/report.pdf`, `POST /ml/predict/{appointment_id}`.
- **Tables:** `model_registry`, `ml_predictions`.
- **Actual production metrics:** accuracy 0.67, precision 0.381, recall 0.3738, F1 0.3774, ROC-AUC 0.624, PR-AUC 0.4328; holdout n=400. Majority baseline accuracy 0.7325.
- **Defects:** `clean()` bypassed in training → NaN breaks logistic baseline; no sklearn `Pipeline`/`ColumnTransformer`; ad-hoc dummies trained/predicted separately; no plot images; no PR curve; no model card.
- **Required modifications:** introduce a single fitted preprocessing pipeline persisted with the model; always clean before split; add PR curve, plots and honest limitations (the model is demonstrably weak).
- **Verification criteria:** artifact reload reproduces metrics; no leakage (transform fitted on train only); metrics in PDF/CSV match `evaluation.json`.

### 5 — Conditional retraining — MISSING

- **Implementation:** none. `ml_synthetic_threshold=2000` is only a synthetic row count.
- **Required modifications:** `MIN_NEW_RECORDS = 20`; model-registry/labelled-record tracking table via migration; count only genuinely labelled records (e.g. completed/no-show outcomes), never registrations; guarded background job with lock, validation, last-good preservation, counter reset only after promotion; admin status fields.
- **Verification criteria:** 19 records → no training; 20 → one job; failure leaves production artifact unchanged; concurrent triggers cannot double-train; admin UI shows count/threshold/version/date/status/metrics.

### 6 — Doctor leave — PARTIAL

- **Implementation:** `DoctorLeave` model, `app/routers/scheduling.py`, `app/services/scheduling_service.py`, `app/services/appointment_service.py::_is_on_leave`.
- **Endpoints:** `GET/POST/DELETE /admin/doctor-leaves`.
- **Tables:** `doctor_leaves`.
- **Tests:** `tests/test_acceptance.py` verifies active leave empties the slot list.
- **Missing:** edit, `is_active`, `created_at`, leave history view with status, holidays table, doctor-facing visibility.
- **Verification criteria:** create/edit/deactivate/activate; bookings blocked only for active leave; history retains inactive records; holiday blocks slots; no deletion of historical leave.

### 7 — Previous treatment history — PARTIAL

- **Implementation:** `app/routers/consultation.py` summary endpoints, `app/routers/patients.py` records/prescriptions/vitals, `app/pdf/generator.py::build_records_pdf`.
- **Endpoints:** `GET /consultation/patients/{patient_id}/summary`, `GET /consultation/appointments/{appointment_id}/summary`, `GET /patients/me/records`, `GET /patients/{patient_id}/records-pdf`.
- **Tables:** `appointments`, `medical_records`, `consultations`, `consultation_diagnoses`, `diagnoses`, `prescriptions`, `prescription_items`, `vitals`, `nursing_notes`, `medical_reports`, `prescription_bills`.
- **Tests:** workflow acceptance assertions on consultations/prescriptions.
- **Missing:** unified chronologically sorted timeline including billing, uploaded reports and generated documents; no fabricated entries; doctor UI mislabels diastolic as heart rate.
- **Verification criteria:** one timeline ordered by date with correct source labels; authorized access only; empty history shows empty state.

### 8 — Patient reports and downloads — MISSING

- **Implementation:** metadata-only `/patients/me/reports`; `MyRecords.tsx` PDF button is a toast.
- **Missing:** authenticated download endpoint for every report category (lab, diagnostic, consultation summary, medical report, generated documents), dates/categories/uploading doctor in UI, ownership checks.
- **Required modifications:** secure `GET /patients/me/reports/{report_id}/download`, generated-document listing, replace fake button with `download()`.
- **Verification criteria:** patient A cannot download patient B's file; no direct storage path exposed; PDF/PNG/JPEG open correctly.

### 9 — Doctor report upload/download — MISSING

- **Implementation:** `MedicalReport` model only; no file endpoints, no storage service, no upload widget.
- **Missing:** multipart upload with PDF/PNG/JPG/JPEG allowlist, MIME+extension+size validation, safe server-generated filenames, storage under configured `STORAGE_DIR`, authenticated download for doctor/patient with object-level authorization, upload history, audit log.
- **Verification criteria:** rejecting `.exe`/mismatched MIME/oversized files; no path traversal; files not world-readable via static route; correct `Content-Disposition`.

### 10 — Billing — PARTIAL

- **Implementation:** `PrescriptionBill` (float amount), `POST /pharmacy/bills/{rx}/pay`, `GET /pharmacy/bills`, `GET /pharmacy/bills/{rx}`.
- **Tests:** acceptance test verifies bill creation/payment after dispensing.
- **Missing:** itemized charges (consultation/medicines/other), quantities/unit prices/subtotals, Decimal-safe totals, payment method/history, statuses `PAID`/`PENDING` as specified, duplicate-payment protection, invoice/receipt PDF, patient bill endpoints/UI.
- **Required modifications:** additive bill line items + payments tables; invoice number; migration backfills existing bills; PDF generator; patient-authenticated endpoints.
- **Verification criteria:** totals recomputed from lines with `Decimal`; repeated payment rejected; PDF opens and matches DB; patient sees only own bills.

### 11 — Patient improvement graphs — MISSING

- **Implementation:** patient vitals tables/API exist; no chart component on patient pages.
- **Required modifications:** date-range filter, five interactive charts from `/patients/me/vitals` (and authorized doctor variant), units in tooltips, loading/empty states, comparison against prior measurement.
- **Verification criteria:** charts render real MySQL values; changing a vital changes the chart after refetch; patient cannot see another patient's series.

### 12 — Nurse care management — PARTIAL

- **Implementation:** `PatientAssignment` with date/shift/status/notes, `app/services/nurse_service.py`, `app/routers/nurse.py`, `GET /patients/me/care-instructions`, `POST /consultation/patients/{id}/care-instructions`, `nursing_notes` model.
- **Endpoints:** `GET /nurse/assignments`, `POST /nurse/patients/{id}/notes` (**broken**), `GET /nurse/patients/{id}/vitals`, `GET /patients/me/nurse-assignment`.
- **Missing:** working nurse notes endpoint, care-instruction PENDING/COMPLETED updates by nurse, care-history timeline, dispensing status in nurse dashboard, medication status join.
- **Verification criteria:** nurse sees only assigned patients; every action timestamped and attributed; other nurses' patients return 404.

### 13 — Nurse vital entry — COMPLETED (core)

- **Implementation:** `Vitals` model (all requested measurements + notes/flags), `POST /nurse/vitals`, abnormal thresholds with explicit confirmation, doctor notification, newest-first history, tests.
- **Defects:** nurse route role gate uses `get_current_user` (wrong role can reach service and get 500); thresholds hardcoded; units inconsistently displayed.
- **Verification criteria:** already tested positive/abnormal/authorization paths; add role-gate test and configurable thresholds.

### 14 — Doctor photo / information card — MISSING

- **Implementation:** `DoctorProfile` has no photo column; `/doctors` returns name/specialization/department; booking UI is a select.
- **Required modifications:** additive `photo_url` column (nullable), API exposure, card component with fallback initials avatar, live availability from real schedules, display on patient dashboard and booking page.
- **Verification criteria:** card shows real profile + availability; missing photo renders fallback; no hardcoded doctor data.

### 15 — Staff account management — PARTIAL

- **Implementation:** `app/routers/admin.py`, `app/services/admin_service.py`, `app/schemas/auth.py`, Argon2/JWT in `app/core/security.py`, `app/core/rbac.py`, `app/core/ids.py`, `UsersPage.tsx`.
- **Endpoints:** `GET/POST/PUT /admin/users`, `DELETE /admin/users/{id}`, `POST /admin/users/{id}/toggle-active`, `POST /admin/users/{id}/reset-password`.
- **Tables:** `users`, `doctors`, `nurses`, `pharmacists`, `admins`, `audit_logs`.
- **Tests:** RBAC matrix, auth tests, seed count test.
- **Defects:** ID format mismatch (`VMH-D-...` vs requested `DOC-XXXX`), hidden newly-created users (`demo_only=True` default), mixed-case usernames cannot log in, no uniqueness check on edit, broken delete guard, no last-admin guard, reset doesn't revoke sessions.
- **Verification criteria:** admin creates doctor/nurse/pharmacist with unique IDs; account inactive → login 403; audit entries present; demo accounts untouched.

---

## Phase B–L implementation evidence (2026-11-30)

All changes below were applied additively. No demo account, clinical record, patient identifier or historical bill was deleted or overwritten. Every destructive-risk migration was first executed against a restored scratch database and inspected before touching the live database.

| Phase | Delivered | Verification evidence |
|---|---|---|
| **A — Audit & backup** | Read-only recursive audit; verified fresh backup before any DB change. | `backups/vmh_hms_20261130-180759.sql` (219,022 bytes after re-dump); restore-verified scratch DB: 42 tables, 7/7 users, 14/14 appointments; scratch dropped. Baseline: 71 passed / 1 skipped, typecheck clean, build succeeded, 113 OpenAPI operations. |
| **B — DB & auth** | Migration `f7c2a9d41e30` closes schema drift; data-preserving downgrade. Case-insensitive identity lookup, lowercase identity writes, logout token ownership, reset-password session revocation, typed admin reset, uniqueness on edit, last-active-admin guard, delete guard, `demo_only=False`, RBAC ignores cancelled/no-show/rescheduled relationships. `schema_is_complete()` now checks columns as well as tables. | Scratch upgrade from restored backup: head `f7c2a9d41e30`, 47 tables, 7 users, 14 appointments, 10 labelled records preserved. Live DB migrated `d4e6f8a2b901 → f7c2a9d41e30` with all demo/clinical data intact. `backend/tests/test_phase_b.py` added; suite **77 passed, 1 skipped**. |
| **C — Staff & scheduling** | Doctor/nurse leave edit endpoints; inactive leave/holiday history retained; only active leave blocks slots; holiday CRUD blocks slots; cross-midnight overlap rejection; calendar holiday entries; doctor/nurse-scoped `GET /staff/my-schedule` and a doctor-dashboard leave/holiday panel. | `backend/tests/test_phase_c.py` **6 passed** (including the scoping/RBAC test); final full suite **114 passed, 1 skipped**. Frontend typecheck/build clean. |
| **D — Appointments & doctor workflow** | Consultation router repaired; consultation + medical record + diagnosis + prescription + pharmacy queue written in one flow; terminal appointments block rewrites; typed standalone prescriptions; nurse status changes restricted to active patient assignments; doctor detail endpoint with real profile/schedule; notification emission after commit. | `backend/tests/test_phase_d.py`; suite **89 passed, 1 skipped in 62.91s**. Frontend typecheck/build clean. |
| **E — Nurse & vitals** | Removed duplicated dead code in `nurse_service.py`; implemented `create_nursing_note`; assignment checks for notes/vitals; `require_roles(Role.NURSE)` on nurse endpoints; `GET /nurse/patients/{patient_id}/notes`; vitals ordered by `Vitals.recorded_at.desc(), Vitals.id.desc()`. | Targeted nurse/RBAC/acceptance run 17 passed / 1 skipped; `backend/tests/test_phase_e.py` 3 passed; full suite **92 passed, 1 skipped**. Frontend typecheck/build clean. |
| **F — Reports, billing & pharmacy** | Secure private report storage with server-generated filenames, PDF/PNG/JPEG allowlist, MIME+extension+size validation, audit logs and no static route; authenticated report download for patient/doctor/nurse/admin; generated-document listing; prescription PDF; itemized `BillItem`/`BillPayment` service using `Decimal`; partial/full payments with idempotency keys; invoice/receipt PDF; patient bill/detail/PDF endpoints and UI; doctor report upload UI; pharmacy itemized bill modal; server-side FEFO allocation, expired-batch exclusion from availability, atomic dispense+billing. | `backend/tests/test_phase_f.py` 4 passed; full suite **96 passed, 1 skipped**. Frontend `npm run typecheck` clean and `npm run build` succeeded (pre-existing large-chunk advisory only). Fresh pre-migration dump `backups/vmh_hms_20261130-phaseF-pre.sql` (219,022 bytes); scratch restore + `alembic upgrade head` reached `b6e2d1a4c9f3` and produced 9 legacy bill lines + 5 payment rows without duplicating revenue; live DB migrated to `b6e2d1a4c9f3` with 7 users, 14 appointments, 9 bills, 9 bill items, 5 payments, 9 invoice numbers preserved. Backend `:8000/health` HTTP 200; frontend `:5174/` HTTP 200 after Phase F UI wiring. |
| **G — Dataset & EDA** | Seeded, de-identified 20,000-row Excel dataset generated from one source (`app/ml/synthetic.py`); README sheet and 20-column data dictionary; `scripts/eda.py` writes JSON summary, Markdown report and five PNG charts; PII-column assertion and injected dirt for cleaning. | `backend/app/ml/data/hospital_dataset.xlsx`, `backend/app/ml/data/eda_summary.json`, `docs/EDA_REPORT.md`, `docs/eda/*.png`; `backend/tests/test_phase_g.py` 3 passed; full suite **102 passed, 1 skipped**. Reruns with the same seed are frame-identical. |
| **H — RF pipeline & controlled retraining** | Single fitted sklearn `Pipeline`/`ColumnTransformer` shared by train and inference; `clean()` always applied; PR curve, plots and Markdown model card; `MIN_NEW_RECORDS=20`, pending-label counter, guarded retraining with audited force override, `ModelTrainingRun` records, counted-label consumption, admin status/card/plot UI and last-good backup/restore. | `backend/tests/test_phase_h.py` 3 passed (19 labels → 409, 20 → one promoted run, labels marked counted, second auto-train → 409); full suite **102 passed, 1 skipped**. Frontend `npm run typecheck` clean and `npm run build` succeeded (pre-existing large-chunk advisory only). `docs/ML_PIPELINE.md` documents provenance, artifacts and rollback. Live forced retrain promoted version `noshow-20261130-142041` (2,010 rows, 10 real labelled + 2,000 synthetic; accuracy 0.8085, ROC-AUC 0.7492, PR-AUC 0.4267) with model card, four plots and a preserved previous-good backup; backend `:8000/health` HTTP 200 and frontend `:5174/` HTTP 200. |
| **I — Analytics UI, graphs & doctor card** | Symmetric `±days` analytics window (recent history plus already-booked near-future appointments); `department_id` filter on timeseries, department load, diagnoses, no-show rate and vitals heat; authenticated CSV export; refresh/loading/error/empty states; doctor-only appointment scoping preserved. Real doctor card with safe `http(s)` photo URL, initials fallback, live schedule and no fabricated doctors/photos; `/appointments/my` exposes `doctor_id`, `doctor_photo_url`, `doctor_specialization`. Patient vitals trends page routed at `/patient/vitals-trends` and added to the sidebar. | `backend/tests/test_phase_i.py` **6 passed** after fixing doctor-row lookup and past-decided no-show fixtures; `test_acceptance_21` re-passed; full suite **113 passed, 1 skipped**. Frontend `npm run typecheck` clean and `npm run build` succeeded (pre-existing large-chunk advisory only). Live filtered analytics, doctor cards, patient trends and CSV toast verified in the browser. |
| **J — LLM provider** | **Intentionally not implemented.** The user cancelled this phase: the existing deterministic, rule-based, patient-only chatbot is the accepted solution. No Ollama/LLM provider, API key or external service was added. | `/api/v1/health/llm` reports `driver: rule_based`; browser quick-reply flow (`My appointments`) produced a real-record assistant reply and screenshot `12-patient-chatbot.png`. |
| **K — Security & deployment hardening** | Removed hardcoded demo passwords from the frontend, docs, scripts and ad-hoc verification helpers; helpers now require `VMH_DEMO_PASSWORD` from the environment. Production config fails closed on placeholder/short `SECRET_KEY`, debug mode and exposed reset codes. Added baseline CSP, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` and `Cache-Control: no-store` to every API response. Docker Compose no longer ships default root/app secrets and reads them from a root `.env`; `.env.example` contains placeholders only. | `backend/tests/test_phase_k.py` **5 passed** (headers, fail-closed config, no bundled password literals, no default Compose secrets); full suite **114 passed, 1 skipped** after the post-walkthrough schedule work. Neither known legacy demo-password literal remains in frontend, docs, scripts, README or Compose. |
| **L — Browser walkthrough** | Live Chrome/CDP walkthrough across patient, doctor, pharmacist, nurse and admin roles: booking with doctor card → doctor confirmation/check-in/consultation/nurse assignment → FEFO dispensing + itemized bill payment → nurse vitals → patient records/prescriptions/bills/vitals trends/chatbot → admin analytics filters + CSV + ML analysis + audit filter. | 16 screenshots in `C:\Users\shela\AppData\Local\Temp\opencode\vmh-e2e-phase-i-shots\` (01–15, including both pharmacy-bill and nurse-schedule checkpoints). Final run: appointment `APT-20261130-0445`, prescription `RX-20261130-0023`, bill paid `₹24.00`. Backend `:8000/health` and frontend `:5174/` HTTP 200 during verification. Walkthrough used only real seeded/demo accounts and real records created through the UI. |
| **M — Final documentation** | This audit now carries Phase I–L evidence plus the post-walkthrough doctor leave/holiday view; `docs/ML_PIPELINE.md`, `docs/EDA_REPORT.md`, `docs/OPERATIONS.md`, `docs/API.md`, `README.md` and `START_HERE.bat` were reconciled with the final implementation and credential policy. | Alembic head `b6e2d1a4c9f3 (head)` unchanged after all phases; final full suite, typecheck and build results recorded below. |

### Status changes proven since the original audit

- **#6 Doctor leave / shift management:** now includes leave editing, active-only blocking, holiday CRUD, cross-midnight overlap checks, calendar entries and a doctor-facing leave/holiday view backed by the staff-scoped schedule endpoint.
- **#7 Previous treatment history:** now has consultation-linked records, chronological vitals, generated-document list, prescription/invoice PDFs and report downloads backed by real rows.
- **#8 Patient reports & downloads:** fake download button replaced by authenticated `download()`; `GET /patients/me/reports/{report_id}/download` enforces object-level ownership; report metadata now includes type, date, filename, uploader and doctor.
- **#9 Doctor report upload:** `POST /reports/patients/{patient_id}` with multipart validation, private storage, audit log and consultation UI implemented.
- **#10 Billing:** itemized lines, payment history, Decimal-safe totals, invoice numbers, idempotent payments, PDF invoice/receipt, patient bill endpoints and pharmacy/patient UIs implemented. Legacy 9 bills backfilled by additive Alembic migration.
- **#12 Nurse care management / #13 Vitals:** working nurse notes, active-assignment authorization, role gates, note history and deterministic vitals ordering implemented.
- **#15 Staff account management:** identity/case/email hardening, safe edit/delete/reset guards, last-admin guard and correct default user listing implemented.
- **Prescription PDF:** implemented from persisted prescription rows with authorized patient/doctor/pharmacy access.
- **Pharmacy workflow:** retained tested FEFO core; billing is now atomic with dispensing, and expired batches no longer inflate availability.
- **#3 Excel dataset/EDA:** reproducible workbook, data dictionary, quality flags, descriptive statistics, class balance, correlations and five charts delivered.
- **#4 Pipeline/plots:** one fitted preprocessing+model pipeline, PR curve, ROC/calibration/importance/confusion plots and model card delivered.
- **#5 Conditional retraining:** 20-verified-label threshold, audited force override, counted-label tracking, last-good preservation and admin status UI delivered.
- **#2 Analytics UI:** department filters, symmetric window, refresh, loading/error/empty states and authenticated CSV export delivered; no-show/completion rates exclude pending appointments and use decided records in the selected window.
- **#11 Patient improvement graphs:** `/patient/vitals-trends` graphs real recorded vitals with measurement selector, date range, units and empty states.
- **#14 Doctor photo / information card:** real directory data only; safe URL allowlist and initials fallback; shown on booking and patient dashboard.
- **#1 LLM provider:** deliberately deferred by user decision; the existing normal/rule-based chatbot remains the supported assistant. No LLM dependency or secret was introduced.

All requested work except the explicitly cancelled LLM provider now has implementation and verification evidence. Do not change the live database head, demo accounts or clinical history without a fresh verified backup and explicit approval.

---

## Verification criteria common to all phases

1. `python -m pytest -q` passes after every phase (new tests added with each change).
2. `npm run typecheck && npm run build` passes after frontend changes.
3. `python -m alembic current` reports the new head; upgrade tested on a scratch copy of the production schema.
4. Live API checks against real MySQL records (no mocked responses for acceptance).
5. Browser walkthrough of the acceptance scenarios with screenshots (completed — 16 screenshots in `C:\Users\shela\AppData\Local\Temp\opencode\vmh-e2e-phase-i-shots\`).
6. No credentials, tokens, API keys or patient identifiers in docs, logs or generated reports (enforced by `backend/tests/test_phase_k.py`).
7. No destructive DB operation without a fresh verified backup and explicit approval.

### Final verification (Phase M)

| Check | Result |
|---|---|
| Backend suite | **114 passed, 1 skipped** (`python -m pytest -q`, final run after the post-walkthrough schedule view) |
| Phase I targeted suite | **6 passed** (`tests/test_phase_i.py`) |
| Phase K targeted suite | **5 passed** (`tests/test_phase_k.py`) |
| Frontend typecheck | `npm run typecheck` clean |
| Frontend production build | `npm run build` succeeded (pre-existing large-chunk advisory only) |
| Alembic head | `b6e2d1a4c9f3 (head)`; unchanged by Phases I–M |
| OpenAPI | 135 operations under `/api/v1` plus `/health` (baseline was 113 at the start of the audit) |
| Live services | backend `http://127.0.0.1:8000/health` HTTP 200; frontend `http://127.0.0.1:5174/` HTTP 200 |
| Browser evidence | 16 PNG screenshots covering every role and the full booking-to-audit chain; final business records `APT-20261130-0445`, `RX-20261130-0023`, paid invoice `INV-20261130-000015` |
| Credential policy | Demo passwords removed from frontend/docs/scripts; local verification scripts read `VMH_DEMO_PASSWORD` from the environment; Docker secrets are required from `.env` |
| Backups | `backups/vmh_hms_20261130-180759.sql` and `backups/vmh_hms_20261130-phaseF-pre.sql`, both restore-verified before destructive-risk migrations |
