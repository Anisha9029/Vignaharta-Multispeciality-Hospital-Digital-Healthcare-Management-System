# Clinical Workflow

This document describes the integrated clinical workflow added to Vighnaharta HMS. It covers the implemented endpoints, role permissions, idempotency rules, and test evidence.

## Scope

The workflow connects:

- Appointment / consultation capture
- Prescription issuance
- Doctor "My Patients" and patient-detail monitoring
- Nurse assignment-scoped vitals and nursing care records
- Patient medical history and patient-facing PDFs
- Admin-configurable vital thresholds and read-only duplicate reporting

The implementation is additive. Existing auth, appointments, pharmacy, billing, and dashboard behavior is preserved.

## Data Model / Migration

Applied Alembic migration: `backend/alembic/versions/c7a1e9f2d4b8_clinical_workflow.py` (head `c7a1e9f2d4b8` on live `vmh_hms`).

Additions:

- `consultations`: `symptom_duration`, `advice`, `amended_at`, `amendment_reason`
- `vitals`: `encounter_id`, `original_values`, `edited_at`, `edited_by`, `notified_at`
- `medical_reports`: `consultation_id`
- `notifications`: `dedupe_key` + unique constraint `(user_id, dedupe_key)`
- `nursing_care_records`: new table for nurse-authored care records with PENDING/COMPLETED status

No destructive DDL. No patient data deleted.

## Consultation Workflow

### Save / Complete

`POST /api/v1/consultation/appointments/{appointment_id}/notes`

Request fields (`ConsultationRequest`):

- `symptoms`, `symptom_duration`, `observations`
- `doctor_notes`, `advice`, `follow_up_date`
- `diagnoses[]` (`name`, optional `notes`, optional `diagnosed_on`)
- `prescription_items[]` (`medicine_id`, `dosage`, `frequency`, `duration_days`, `quantity`, `instructions`)
- `attachment_report_ids[]` (existing patient medical report IDs to link to the consultation)
- `complete` (bool)
- `amend` (bool, completed consultations only)
- `amendment_reason` (required when `amend=true`)

Behavior:

- Transactional save (`db.rollback()` on failure).
- Draft saves update the same consultation for the appointment.
- Diagnosis rows are de-duplicated per consultation/record/name.
- Attachment report IDs are ownership-checked against the patient and linked via `medical_reports.consultation_id`.
- Completion creates/updates clinical records and, when prescription items are present, creates a prescription once.
- Repeated completion is rejected with HTTP 409; it does **not** create duplicate consultations, medical records, prescriptions, or diagnosis rows.
- Completed consultations are read-only by default. Amendments require `amend=true` and `amendment_reason`; amendment writes `CONSULTATION_AMENDED` audit event and updates `amended_at`.

### Read APIs

- `GET /api/v1/consultation/appointments/{appointment_id}/summary` - doctor/nurse/admin; assignment-scoped for nurse, doctor-owned for doctor.
- `GET /api/v1/consultation/patients/{patient_id}/summary` - doctor/nurse/admin; includes consultations, nursing notes, nursing care records, vitals, diagnoses, reports, prescriptions.
- `GET /api/v1/consultation/patients/{patient_id}/timeline` - chronological clinical timeline including nursing care records.
- `GET /api/v1/consultation/patients/{patient_id}/consultations/{consultation_id}/pdf` - doctor/admin consultation PDF.

## Doctor My Patients

- `GET /api/v1/doctors/me/patients` - real patients derived from appointments/consultations/assignments for the authenticated doctor. Returns appointment counts, last/next appointment, assigned nurses, latest vitals, active conditions.
- `GET /api/v1/doctors/patients/{patient_id}/vitals` - doctor-authorized vital history with optional `from_date`, `to_date`, `nurse_id`, `abnormal_only`, `limit`. Includes per-nurse attribution and latest reading.
- `GET /api/v1/doctors/patients/{patient_id}/care-records` - nurse-authored care records for doctor review.
- `GET /api/v1/doctors/patients/{patient_id}/history` - full clinical history payload.
- `GET /api/v1/doctors/patients/{patient_id}/history/pdf` - medical history PDF.
- `GET /api/v1/doctors/patients/{patient_id}/vitals/pdf` - vitals report PDF.

Authorization: doctor endpoints require doctor role and patient-level access (`can_access_patient` / appointment or assignment relationship). Cross-doctor access is denied.

## Nurse Workflow

- Nurse dashboard/assignments remain assignment-scoped.
- `POST /api/v1/nurse/vitals` - record vitals for assigned patient; abnormal values return 422 `ABNORMAL_VITALS` unless `confirm_abnormal=true`.
- `PUT /api/v1/nurse/vitals/{vital_id}` - edit own vital record; prior values snapshot into `original_values`, sets `edited_at`/`edited_by`.
- `POST /api/v1/nurse/care-records` - create PENDING/COMPLETED care record for assigned patient.
- `GET /api/v1/nurse/patients/{patient_id}/care-records` - list care records.
- `POST /api/v1/nurse/care-records/{id}/complete` - mark PENDING as COMPLETED; repeated completion returns 409.
- `GET /api/v1/nurse/patients/{patient_id}/care-records/pdf` - nursing care PDF.

Nurses cannot edit doctor diagnoses, doctor notes, prescriptions, or advice.

## Patient History

- `GET /api/v1/patients/me/medical-history` - self-scoped history: consultations, vitals, prescriptions, reports, nursing notes/updates, care records, timeline.
- `GET /api/v1/patients/me/medical-history/pdf`
- `GET /api/v1/patients/me/consultations/{consultation_id}/pdf`
- `GET /api/v1/patients/me/nursing-updates`

Patients can only access their own records.

## Admin

- `GET /api/v1/admin/vital-thresholds`
- `PUT /api/v1/admin/vital-thresholds`
- `GET /api/v1/admin/clinical-duplicates` - read-only duplicate candidate report; includes `read_only=true`, `destructive_action_taken=false`, `requires_user_approval_for_cleanup=true`.

## PDF Theme

All clinical PDFs use the shared navy/teal/white hospital theme in `backend/app/pdf/generator.py`:

- header band with report title and hospital identity
- metadata block, section cards, wrapped tables
- footer with confidentiality note and page numbers
- multi-page support via ReportLab Platypus

Builders: consultation, vitals, nursing care, medical history; existing prescription/bill/ML builders retained.

## Test Evidence

Executed on 2026-12-01 in `V:\Anisha\backend` against real MySQL `vmh_hms` (additive migration applied):

```text
.venv\Scripts\python.exe -m pytest tests -q
139 passed, 1 skipped, 19 warnings in 156.87s (0:02:36)
```

New clinical workflow tests: `tests/test_clinical_workflow.py` (15 tests, SQLite transaction fixture via `test_phase_d.api_env`) covering consultation capture/idempotency/amendment, doctor My Patients, vitals attribution/range/abnormal filter, nurse care lifecycle/RBAC, patient history scoping, configurable thresholds, notification dedupe, PDFs, duplicate report read-only, vitals edit audit.

Live MySQL verification: `tests/test_clinical_workflow_mysql.py` (10 tests) covering applied schema columns/tables, real doctor My Patients data, live vitals/history reads, real consultation/history PDFs, patient self-scope, threshold defaults, duplicate report read-only, nurse assignment/care-record read, notification dedupe-row integrity.

Frontend production build:

```text
cd V:\Anisha\frontend; npm run build
✓ built (tsc -b && vite build)
```

## Known Live-Data Note

The live DB contains pre-existing duplicate diagnosis rows (audit reported `patient_id=3, record_id=None, name='Browser E2E viral fever' x9`). The duplicate report endpoint exposes this as read-only. **No destructive cleanup was performed.** Any cleanup requires explicit user approval and a reviewed plan.
