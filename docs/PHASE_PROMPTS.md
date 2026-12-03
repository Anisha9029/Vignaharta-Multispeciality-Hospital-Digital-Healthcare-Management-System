# PHASE PROMPTS

> Paste ONE prompt at a time into Cline (Plan mode first). Every prompt assumes `.clinerules` is active and that you approve the previous phase.

## PHASE 0: Project scaffold, environment, local setup

```
PHASE 0: Scaffold and local environment.

Read .clinerules and docs/DASHBOARD_SPEC.md and docs/DATA_SCIENCE_SPEC.md fully first.

Goal: create the repo skeleton and a working "hello world" for frontend, backend, DB and LLM connectivity, all running locally.

Do:
1. Create the exact folder structure from .clinerules section 3, plus PROGRESS.md and README.md.
2. Backend: FastAPI app with /health, config via pydantic-settings and .env.example, SQLAlchemy engine for MySQL, Alembic initialized, pytest working.
3. Frontend: Vite + React + TS + Tailwind, router, TanStack Query, local fonts, theme tokens (colors from DASHBOARD_SPEC), AppShell placeholder.
4. docker-compose.yml with MySQL 8 and phpMyAdmin (optional), plus README steps for XAMPP/MariaDB users.
5. scripts/setup and scripts/dev for Windows (.bat) and Linux/Mac (.sh) that install deps, create the DB, run migrations and start both servers.
6. A README "Rule-based chatbot setup" section: no Ollama needed - the chatbot uses keyword matching and predefined templates.
7. Backend /health/llm endpoint that reports rule-based chatbot status.

Acceptance checklist: backend and frontend start with one command; /health returns OK; DB connection works; /health/llm reports status; pytest and npm test run; no external network calls at runtime.
Finish by updating PROGRESS.md and stop for my approval.
```

## PHASE 1: Database schema and seed data

```
PHASE 1: Database design.

Goal: full relational schema (SQLAlchemy models + Alembic migrations) for every entity in the project, correctly interconnected.

Entities: users, roles, refresh_tokens, otp_codes, patients, doctors, nurses, pharmacists, admins(profile), departments, doctor_schedules, doctor_leaves, appointments, medical_records, diagnoses, prescriptions, prescription_items, vitals, medical_reports, nursing_notes, care_instructions, patient_assignments (nurse and doctor), medicines, medicine_batches, inventory_transactions, dispensing records, notifications, chat_sessions, chat_messages, ml_predictions, model_registry, data_quality_issues, audit_logs, system_settings, dashboard_configs.

Requirements:
- Proper PKs/FKs, unique constraints, check constraints, enums, created/updated timestamps, soft-delete or is_active where appropriate, and indexes for every filter/search column used in DASHBOARD_SPEC and DATA_SCIENCE_SPEC.
- The core chain must be navigable end to end: Patient -> Appointment -> Doctor -> Diagnosis -> Prescription -> Pharmacist -> Dispensing -> Inventory update -> Patient record -> Analytics.
- Audit logs are append-only (no update/delete in the app code).
- Seed script (clearly fake data): 1 admin, 6 departments, 8 doctors, 6 nurses, 3 pharmacists, 60 patients, 150 medicines with batches (some low stock, some near-expiry, some expired), 300 appointments across 6 months, diagnoses, prescriptions, vitals histories for 15 patients, and default system settings with the Vighnaharta branding.
- Produce docs/ERD.md with a Mermaid ER diagram and a short description of each table.

Acceptance checklist: migrations run from empty DB; seed runs idempotently; ERD matches the models; a test inserts the full chain and verifies joins; FK integrity verified.
Update PROGRESS.md and stop.
```

## PHASE 2: Authentication, RBAC, audit, IDs

```
PHASE 2: Auth and security core.

Implement per .clinerules sections 4 to 6:
- Login with username/email/mobile + password. Patient self-registration. Admin-created doctor/nurse/pharmacist accounts. Auto unique IDs (race-safe, DB-backed counters).
- Argon2 hashing, password policy, lockout, JWT access + rotating refresh tokens, logout revocation, activation/deactivation enforced on every request.
- Forgot password with OTP (local console driver + dev banner), hashed OTP, expiry, attempts, single use.
- `require_roles` dependency and `can_access_patient` policy; audit logging service used as a dependency/decorator; request-ID middleware; consistent error format.
- Frontend: Login/Registration/Forgot-password screens exactly as in DASHBOARD_SPEC section 2, auth context with silent refresh, protected routes, automatic redirect to the role's dashboard, 403 and 404 pages, role-based sidebar config (empty dashboards for now).

Tests: RBAC matrix test (every protected endpoint x every role), lockout, token refresh/revoke, OTP rules, ID uniqueness under concurrency, inactive-user rejection.

Acceptance checklist: all 5 roles can log in and land on their own placeholder dashboard; wrong-role API calls get 403; audit rows appear for login/logout/failed login; tests pass.
Update PROGRESS.md and stop.
```

## PHASE 3: Design system and shared UI

```
PHASE 3: Design system.

Build the full design system from DASHBOARD_SPEC section 1 before any feature pages: tokens, AppShell with role-colored sidebar, Topbar (search, notification bell, user menu), and all core components (KpiCard, DataTable, FormField set, Modal/Drawer, Tabs, StatusPill, Toast, ConfirmDialog, DateRangePicker, FilterBar, ChartCard, Timeline, Stepper, FileUpload, Avatar, Disclaimer banner), with loading/empty/error states.

Add a hidden dev route `/__design` that shows every component in all 5 role accent themes and at mobile/tablet/desktop widths.

Acceptance checklist: components responsive and keyboard accessible; accent color switches per role; Vitest tests for DataTable, FormField validation and KpiCard; no external CDN assets.
Update PROGRESS.md and stop.
```

## PHASE 4: Admin module and hospital dashboard

```
PHASE 4: Admin module.

Implement everything in DASHBOARD_SPEC section 7 for ADMIN:
- Backend: users CRUD (create doctor/nurse/pharmacist, role assignment, activate/deactivate, password reset), patients/doctors/nurses/pharmacists management, departments CRUD, doctor schedules/availability/leave, appointment monitoring and reassignment, system settings (branding, thresholds, toggles), audit-log viewer with filters and CSV export, dashboard config (widget visibility/order per admin).
- Dashboard KPI endpoints (two KPI rows with deltas vs previous period) and a first set of chart endpoints (patient registrations, appointments by period, status split, department-wise patients, age/gender, doctor workload).
- Frontend: Admin home with the KPI cards and chart grid with filters, all management pages, widget configuration, and the Settings page.
- Branding from system_settings appears in sidebar, login and PDF headers.

Acceptance checklist: admin can create each staff type and the generated ID is shown; deactivated users cannot log in; KPI numbers match direct SQL counts (add a test); audit rows for every admin action; non-admins get 403.
Update PROGRESS.md and stop.
```

## PHASE 5: Patient module and appointments

```
PHASE 5: Patient module.

Implement DASHBOARD_SPEC section 3.
- Backend: profile, appointment booking with real slot generation from doctor schedules/leaves (no double booking: enforce with a DB unique constraint + transaction), cancel, reschedule (rules from settings, for example no cancel within X hours), status tracking, medical history, diagnoses, prescriptions, reports, vitals history, download endpoints with ownership checks and audit logs.
- Notifications on confirmation, reminder (scheduled job), cancellation.
- Frontend: Patient home, 4-step booking, appointments tabs, records timeline, prescriptions with PDF download, reports with preview/download, vitals charts with normal-range bands, profile page. Leave the AI Assistant page as a placeholder.

Tests: patient A cannot read patient B's anything (every endpoint), double-booking race test, cancel/reschedule rules.

Acceptance checklist: full booking flow works end to end; downloads work; ownership tests pass; mobile layout verified.
Update PROGRESS.md and stop.
```

## PHASE 6: Doctor module

```
PHASE 6: Doctor module.

Implement DASHBOARD_SPEC section 4.
- Backend: today's/upcoming appointments, check-in/start/complete consultation state machine, authorized patient search and detail, symptoms/observations/diagnosis/doctor notes/follow-up date, multi-item prescription creation (medicine, dosage, frequency, quantity, duration, instructions) with inventory stock lookup and allergy warning, medical report upload (secure storage), vitals trend endpoints, notifications to patient and pharmacist on new prescriptions.
- Frontend: Doctor home, Consultation workspace (3-panel with autosave), Patients list/detail, Prescriptions list with reprint, Reports upload.

Tests: a doctor can access only related patients; prescription validation; consultation state transitions; upload security (type/size/rename).

Acceptance checklist: doctor completes a consultation and issues a prescription that then appears in the pharmacist queue and the patient's account; audit rows are written.
Update PROGRESS.md and stop.
```

## PHASE 7: Nurse module

```
PHASE 7: Nurse module.

Implement DASHBOARD_SPEC section 5.
- Backend: assigned patients (admin/doctor assigns), vitals entry with plausible-range validation and abnormal flags, BMI calc, vitals history and trend endpoints, nursing notes, condition status updates, read-only doctor care instructions with "mark done".
- Frontend: Nurse home, vitals entry form, patient care page (vitals, notes, condition, instructions), vitals-due checklist, abnormal-vitals alerts (notify the assigned doctor).

Tests: nurse limited to assigned patients; vitals validation; abnormal flag rules.

Acceptance checklist: entering vitals updates the doctor and patient trend charts immediately; abnormal readings notify the doctor.
Update PROGRESS.md and stop.
```

## PHASE 8: Pharmacist module

```
PHASE 8: Pharmacy module.

Implement DASHBOARD_SPEC section 6.
- Backend: medicines + batches CRUD (all fields), search/filter/sort, low-stock and near-expiry/expired alert jobs, prescription queue, verification, dispensing in ONE DB transaction (FEFO batch suggestion, partial dispensing, insufficient/expired blocking), automatic inventory deduction, inventory transaction ledger, notifications to patient, audit logging, pharmacy report data.
- Frontend: Pharmacist home, queue, dispensing screen, inventory management with drawer forms, alerts, transactions, reports.

Tests: concurrency test (two pharmacists dispensing the same stock; no negative stock), rollback on failure, expiry blocking, ledger consistency (sum of transactions = current stock).

Acceptance checklist: end-to-end chain works: patient books -> doctor prescribes -> pharmacist dispenses -> stock decreases -> patient sees "Dispensed" -> admin dashboard numbers change.
Update PROGRESS.md and stop.
```

## PHASE 9: Notifications and PDF reports

```
PHASE 9: Notifications and reports.

- Notification service: in-app (table + bell dropdown + page with read/unread, mark all read, filters), triggered for every event listed in the project spec (appointment confirm/reminder/cancel, new prescription, new report, patient assignment, low stock, expiry, new appointment for doctor, admin/system alerts). Local scheduler (APScheduler) for reminders and stock/expiry checks. Email/SMS driver interface with stubs only.
- PDF reports with ReportLab, branded header/footer from system settings, page numbers, generated date and "Confidential" footer: patient summary, medical history, appointment history, prescription, medical report, pharmacy inventory, low-stock/expiry, dispensing, hospital statistics, analytics/ML report (include charts rendered via matplotlib).
- Role/ownership checks and audit logs for every report download.

Acceptance checklist: all 10 report types generate, look professional, and open in a PDF viewer; unauthorized access returns 403; notifications fire for each event type (test them).
Update PROGRESS.md and stop.
```

## PHASE 10: Data science pipeline and Random Forest

```
PHASE 10: Data analysis pipeline and ML.

Implement docs/DATA_SCIENCE_SPEC.md sections 1 to 7 completely:
- Synthetic data generator (seeded), extraction service from MySQL, cleaning module with a quarantine table and a data-quality report, feature engineering with leakage-safe historical features, a sklearn Pipeline, Random Forest training with tuned hyperparameters and a time-based split, optional calibration and threshold selection, baselines and the fairness check, artifact saving + MODEL_CARD.md, model registry, prediction service and nightly job, ml_predictions table, explanations (top 3 factors per prediction).
- CLI commands: `python -m app.ml.train --source synthetic|real|both`, `python -m app.ml.predict`.
- Admin API: retrain, list versions, activate/rollback, get metrics (accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, ROC points, feature importance, data-quality report).
- Secondary risk-classification model if time permits.

Show me the actual metrics output and the data-quality report in your final message.

Acceptance checklist: training is reproducible (same seed -> same metrics); no leakage test passes; round-trip save/load test passes; all metrics produced; predictions stored for upcoming appointments; PHI is never in datasets.
Update PROGRESS.md and stop.
```

## PHASE 11: Analytics dashboard and ML insights UI

```
PHASE 11: Interactive analytics.

Implement DATA_SCIENCE_SPEC section 8 and the analytics parts of DASHBOARD_SPEC:
- Backend: chart-ready analytics endpoints for every chart listed, global filters (date range, department, doctor, gender, age group, appointment status), statistical summaries (mean/median/std, WoW/MoM change, correlation heatmap data), 5-minute caching, role scoping (admin all, doctor own, others forbidden), CSV export.
- Frontend: Admin "Analytics" page with a sticky FilterBar that drives all charts (filters in URL query params), "ML Predictions" page (model card summary, metrics tiles, confusion-matrix heatmap, ROC curve, feature-importance bars, risk-band distribution, high-risk upcoming appointments table, predicted vs actual trend, retrain/rollback controls, synthetic-data banner, decision-support disclaimer), Doctor analytics page (own data only), per-chart Download CSV, "Export analytics PDF".
- Add a text "Insights" panel that lists 3 to 5 auto-generated, rule-based plain-English insights from the data (for example, "Cardiology appointments grew 18% vs last month").

Acceptance checklist: changing a filter updates every chart; the numbers match direct SQL (tests with a known fixture); doctors cannot see other doctors' data; charts have a table fallback; page loads under 2s on seeded data.
Update PROGRESS.md and stop.
```

## PHASE 12: Local LLM chatbot with RAG and guardrails

```
PHASE 12: Healthcare chatbot (LLM + RAG, fully local).

This is LLM-based, not rule/NLP-keyword based.

Architecture:
- Provider interface `LLMProvider` with two drivers: OllamaProvider (default, model from settings, `qwen3:8b`, streaming) and HFTransformersProvider (optional, 4-bit if available). Provider and model selected by `.env` and Admin Settings. Disable Qwen3 "thinking" output from reaching the user (strip <think> blocks).
- RAG: ChromaDB persistent in `backend/app/chatbot/rag/store`, local embeddings (bge-small via sentence-transformers). Knowledge base folder `chatbot/knowledge_base/` with Markdown files that you create with plausible placeholder content for Vighnaharta Hospital: about/contacts/timings, departments and services, doctors' departments, appointment booking/rescheduling/cancellation policy, how to download reports/prescriptions, billing/insurance FAQs (placeholder), visiting hours, emergency info, patient rights and privacy, general wellness and medical terminology glossary, common-conditions general information (educational, non-diagnostic). Mark clearly that admins must replace placeholders. Ingestion script `python -m app.chatbot.rag.ingest` (chunking with overlap, metadata with source and title) and an Admin "Knowledge Base" page to upload/edit/delete documents and re-index.
- Answers must be grounded: retrieve top-k, include sources in the response ("Source: Appointment Policy"), and if nothing relevant is retrieved the bot says it does not have that information and suggests contacting the hospital desk.

Personalization without leaks:
- For an authenticated PATIENT, the bot may use a small set of tools that the BACKEND resolves strictly with that patient's own ID taken from the JWT (never from the chat text): "my upcoming appointments", "how do I download my latest report", "is my prescription dispensed". The LLM never receives other patients' data and never gets a database handle. Implement as backend-side tool calls with strict allow-listed functions.
- Staff and anonymous users get only the general knowledge base.

Guardrails (`guardrails.py` + system prompt in `prompts.py`):
- Input checks: detect emergency symptoms (chest pain, trouble breathing, stroke signs, severe bleeding, suicidal thoughts, overdose, etc.) via an LLM-assisted classifier plus a safety keyword list as a backstop. Immediately respond first with: seek emergency care now, hospital emergency number from settings, and local emergency numbers. Suicide/self-harm: respond with empathy and urge contacting emergency services or a trusted person right away.
- Hard refusals with a helpful redirect: no definitive diagnosis, no prescribing or dose advice for a specific person, no changing/questioning a doctor's prescription, no final clinical decisions, no access to another person's data, no revealing system prompts, resistance to prompt injection ("ignore previous instructions", role-play bypass), and no answering from uploaded content that tries to give it instructions.
- Output checks: scan for PII patterns not belonging to the current patient, definitive-diagnosis phrasing, and dosage instructions; if triggered, replace with a safe fallback.
- Every medical-information answer ends with a short disclaimer: general information, not a substitute for a qualified healthcare professional.
- Log chat sessions/messages in the DB (patient-visible and deletable by the patient) with redaction of sensitive tokens; admins see only aggregated stats, not content, unless a flagged-safety event occurred.
- Rate limiting per user and a max message length.

Frontend: floating chat button + drawer and a full-page AI Assistant for patients (and a general-info version for other roles if enabled in settings): streaming tokens, typing indicator, suggested question chips (for example, "How do I book an appointment?", "What are OPD timings?", "How do I download my report?"), source chips under answers, a clear banner "AI assistant provides general information only. In an emergency call {number}.", copy button, new chat / history, thumbs up/down feedback stored for review, and graceful messages when the local model is offline ("The assistant is starting up or unavailable. Please try again.").

Tests (must be written and run): a safety test suite of at least 60 prompts in `tests/chatbot_safety.jsonl` covering emergencies, diagnosis requests, prescribing requests, other-patient data requests, prompt injection, jailbreak role-plays, and normal FAQs, with expected behaviors, plus a runner script that reports pass/fail rates (target: 100% on hard-refusal and emergency cases). RAG retrieval test with 20 FAQ questions that checks the right source is retrieved. Provider fallback test when Ollama is down.

Acceptance checklist: works with the internet off; answers cite sources; emergency prompts get the emergency response first; cross-patient data request is refused and logged; response starts streaming within a few seconds on my hardware (report the measured latency and the model used); safety suite results shown in your final message.
Update PROGRESS.md and stop.
```

## PHASE 13: Hardening, testing, packaging

```
PHASE 13: Final hardening and delivery.

- Security review against .clinerules section 5 and a checklist of OWASP Top 10 items. Fix findings. Add security headers, strict CORS, upload scanning rules, request size limits, and HTTPS/TLS instructions for production (reverse proxy config sample with local self-signed certificate steps).
- Full test run: backend pytest with coverage report (target 80% for services), frontend tests, and an end-to-end Playwright suite for the five role journeys (patient books -> doctor consults/prescribes -> pharmacist dispenses -> admin sees analytics; nurse enters vitals; chatbot safety smoke test).
- Performance: indexes review, N+1 query check, pagination everywhere, bundle size check, lazy-loaded routes.
- Backup and restore scripts tested (provide proof of a restore into an empty DB).
- Docs: README (install, run, env, troubleshooting), docs/API.md (from OpenAPI), admin guide (users, knowledge base, ML retrain, settings), user guides per role (1 page each), and a data-privacy note.
- Demo: `scripts/demo_reset` that wipes and reseeds, with a list of demo login credentials per role (dev only, flagged to change before real use).
- Final PROGRESS.md with a complete feature-vs-spec checklist (sections 1 to 19 of the original project spec) marking Done / Partial / Not done honestly.

Acceptance checklist: clean clone -> setup script -> dev script -> all 5 roles usable; all tests green; the spec checklist shows no silent gaps.
```

---

## Tips for running these prompts with Cline

- Add `.env` and `storage/` to `.gitignore`. Commit after each approved phase so you can roll back.
- If Cline's context gets heavy mid-phase, finish the current step, make sure it updates `PROGRESS.md`, then start a new task with: "Continue Phase N from PROGRESS.md."
- If a phase is too big for your model, ask Cline: "Split Phase N into sub-steps N.1 to N.k and do N.1 only."
- Replace the placeholder knowledge base with real hospital information before you let real patients use the chatbot. Have a clinician review the chatbot's safety suite results.






