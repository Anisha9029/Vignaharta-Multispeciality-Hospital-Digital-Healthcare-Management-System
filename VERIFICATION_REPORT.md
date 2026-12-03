# Vighnaharta HMS — Repair Verification Report

Date: 2026-11-29

## Implemented

- **Doctor scheduling**: working days, configurable MORNING/EVENING/NIGHT times, start/end, duration, breaks, max appointments per slot, availability, edit, calendar, overlap prevention, leave/unavailability.
- **Nurse scheduling**: shifts, working days, ward, availability, max workload, leave, overlap/double-booking prevention; dashboard shows current/next assigned shift.
- **Booking**: dynamic slots derived from real schedules; breaks, leave, unavailable and booked slots removed; per-slot capacity revalidated at booking; doctor row lock prevents concurrent double-booking; hospital-local timezone applied (including night shifts).
- **Clinical/operational workflows**: doctor confirm → check-in → start → consultation notes/diagnosis/prescription → nurse assignment; pharmacist FEFO dispensing (including split across batches), bill creation and payment, stock/inventory updates; nurse vitals with abnormal confirmation and doctor notification; admin KPIs, analytics, scheduling, and audit log filtering.
- **Accounts/startup**: exactly seven active demo accounts (1 admin, 2 doctors, 2 nurses, 1 patient, 1 pharmacist), password supplied only by the local seed/administrator; idempotent seed; `START_HERE.bat` starts MySQL with explicit `my.ini`, runs migrations/seed, waits for health, and requires no Ollama/external AI.
- **Persistence**: existing data and medical records preserved; migration `d4e6f8a2b901_workflow_repair_scheduling.py` applied at head; full pre-repair backup at `backups/vmh_hms_pre_repair_20261129-192139.sql`.

### Additional defects found during browser verification and fixed

1. Doctor "Assign nurse" modal called an admin-only endpoint → added doctor-accessible `/consultation/nurses`.
2. Prescription bills stored the public `RX-...` id instead of the numeric FK → fixed creation/lookups and backfilled affected dispensed prescriptions; added a regression assertion.
3. Dispensed prescriptions disappeared from the queue with no way to pay their bill → added `GET /pharmacy/bills` and a "Bills & payments" UI section.
4. FEFO preselection used only the earliest batch, which could be short of stock → allocations now split across FEFO batches and the backend already supports multiple batch lines per item.
5. `/nurse/assignments` returned only two fields, so the ward dashboard had no dates/status → now returns full assignment rows; `/nurse/patients/{id}/vitals` now returns newest-first history.
6. Demo nurse profiles had null ward/shift → seed fills them from the roster; dashboard banner falls back to the next scheduled shift.
7. `StatusBadge` crashed on a null schedule shift, blanking the doctor-scheduling page → now null-safe.

## Tested (automated / non-browser)

- `python -m pytest -q tests/test_acceptance.py` → **21 passed**.
- `python -m pytest -q` (full backend suite) → **71 passed**.
- `python -m compileall -q app tests/test_acceptance.py` → exit 0.
- Frontend `npm run typecheck` and `npm run build` → clean (only the pre-existing large-chunk advisory).
- `python -m alembic current` → `d4e6f8a2b901 (head)`.
- `python -m app.db.seed.seed` → `demo seed verified: 7 demo accounts` / `seed complete` on repeated runs.
- Backend `http://127.0.0.1:8000/health` and frontend `http://127.0.0.1:5174/` → HTTP 200.

## Browser-verified (Chrome via CDP, live UI)

Complete walkthrough passed in one run (`vmh_e2e.py`), with screenshots in
`C:\Users\shela\AppData\Local\Temp\opencode\vmh-e2e-shots\`:

1. **Patient** (`patient1`): picked 2026-11-30, saw dynamic slots, booked `APT-20261129-0083` at 08:00; appointment persisted and appeared on the dashboard.
2. **Doctor** (`doctor1`): confirmed, checked in, started, assigned nurse, added diagnosis/medicine, completed consultation → `RX-20261129-0012` issued.
3. **Pharmacist** (`pharma1`): saw the prescription in the FEFO queue, dispensed, opened the new bill from "Bills & payments", paid it; bill status verified in DB.
4. **Nurse** (`nurse1`): banner showed `Shift: MORNING · Ward: ICU` and `Next scheduled shift: 2026-11-30 · MORNING 06:00–14:00 · ICU`; recorded vitals; a "New Vitals Report" notification was created for the doctor.
5. **Patient**: prescription showed as ready/dispensed and the assigned nurse was visible.
6. **Admin** (`admin`): dashboard KPIs, doctor scheduling, nurse scheduling, analytics, and audit log all rendered; filtering on `APPOINTMENT_BOOKED` returned rows.

Screenshots: `01-login` … `15-audit` (plus `15-audit-filtered`), 16 PNG files.

## Notes

- The browser walkthrough intentionally created real demo records in the live database (appointments `APT-20261129-0069` … `0083`, prescriptions `RX-20261129-0004` … `0012`, their bills, vitals and notifications). These were left in place to preserve history; they are verification artifacts, not patient data from before the repair.
- The only outstanding non-blocking items are pre-existing warnings: Starlette/passlib/sklearn deprecations and the Vite chunk-size advisory.
