# Vital Monitoring

This document describes configurable vital thresholds, abnormal detection, nurse recording/editing, doctor monitoring, notifications, and PDFs.

## Captured Vitals

`Vitals` records store:

- Patient identity: `patient_id`
- Clinical context: `encounter_id` (optional), assignment linkage through nurse/patient assignment
- Recorder: `recorded_by` (nurse profile id), `recorded_by_user_name`
- Values: `bp_systolic`, `bp_diastolic`, `blood_sugar`, `temperature_c`, `heart_rate`, `spo2`, `respiratory_rate`, `weight_kg`
- Notes: `notes`
- Abnormal metadata: `is_abnormal`, `abnormal_flags` (JSON/text), `notified_at`
- Audit: `original_values`, `edited_at`, `edited_by`
- Timestamp: `recorded_at`

New readings are appended as new rows; existing readings are never overwritten by normal recording.

## Default Thresholds

Defined in `backend/app/core/vital_thresholds.py`. Defaults are conservative adult reference ranges and are **not diagnoses**; flags require clinician review.

| Vital | Min | Max | Label |
|---|---:|---:|---|
| `temperature_c` | 35.0 | 38.0 | temperature outside 35-38 C |
| `bp_systolic` | 90 | 140 | systolic BP outside 90-140 mmHg |
| `bp_diastolic` | 60 | 90 | diastolic BP outside 60-90 mmHg |
| `heart_rate` | 50 | 120 | heart rate outside 50-120 bpm |
| `spo2` | 94 | none | SpO2 below 94% |
| `respiratory_rate` | 12 | 20 | respiratory rate outside 12-20 /min |
| `blood_sugar` | 70 | 200 | blood sugar outside 70-200 mg/dL |
| `pain_level` | none | 6 | pain level 7 or higher |

`pain_level` is supported by the threshold evaluator; current vitals form/API captures the core clinical vitals listed above.

## Admin Override API

- `GET /api/v1/admin/vital-thresholds` - returns effective merged thresholds.
- `PUT /api/v1/admin/vital-thresholds` - body `{ "thresholds": { "<key>": { "min": ..., "max": ..., "label": ... } } }`.

Overrides are stored as JSON in `system_settings.key = "vital_thresholds"`. Unspecified keys/ranges fall back to documented defaults. Invalid stored JSON falls back to defaults.

## Nurse Recording / Edit

### Record

`POST /api/v1/nurse/vitals` (nurse only, assigned patient required)

- Evaluates abnormal values against configured thresholds.
- If abnormal and `confirm_abnormal` is false, returns 422:

```json
{
  "detail": {
    "code": "ABNORMAL_VITALS",
    "message": "Abnormal values detected",
    "reasons": ["..."]
  }
}
```

- If confirmed/normal, appends a new vitals row.
- Links `encounter_id` when supplied.
- Creates deduped critical notification for the assigned/responsible doctor.

### Edit

`PUT /api/v1/nurse/vitals/{vital_id}` (nurse owner only)

- Snapshots previous values into `original_values` before update.
- Sets `edited_at` and `edited_by`.
- Re-evaluates abnormal flags from current configured thresholds.
- Preserves actual measured values; no auto-diagnosis.

## Abnormal Alerts / Notifications

- Abnormal confirmed readings notify the responsible doctor (`NotificationService.notify`).
- Dedupe key format: `vitals:{patient_id}:{vital_id}:abnormal`.
- `notifications` has unique `(user_id, dedupe_key)`; IntegrityError is handled by returning the existing row.
- Duplicate notifications for the same vital event are suppressed.
- Alerts are clinician-review signals, not diagnoses.

## Doctor Monitoring

`GET /api/v1/doctors/patients/{patient_id}/vitals`

Query params:

- `from_date=YYYY-MM-DD`
- `to_date=YYYY-MM-DD`
- `nurse_id=<nurse profile id>`
- `abnormal_only=true|false`
- `limit` (default 200, max 500)

Response includes:

- `patient_id`
- `count`
- `latest` reading
- `readings[]` with nurse attribution (`nurse_id`, `nurse_name`, `recorded_by_user_name`), abnormal flags, notes, audit fields

Doctor UI (`frontend/src/pages/doctor/DoctorPatientDetail.tsx`) provides:

- Latest snapshot cards
- Date range and abnormal-only filter
- Per-nurse attribution in table
- Simple trend charts for temperature, heart rate, SpO2, systolic BP
- Abnormal flags and nursing notes
- PDF download

Access is doctor/admin only and patient-authorization enforced.

## PDF Export

`GET /api/v1/doctors/patients/{patient_id}/vitals/pdf`

The vitals PDF includes patient identity, date range/filter metadata, latest reading summary, and a tabular history with recorder, values, abnormal flag, and notes. It uses the shared navy/teal/white theme with page numbers.

## Test Evidence

Automated tests cover:

- abnormal confirmation path and abnormal flag persistence
- vitals append behavior (new rows)
- edit audit snapshot (`original_values`, `edited_at`)
- doctor history/range/abnormal filter/nurse attribution
- doctor authorization denial
- configurable thresholds API and evaluator behavior
- notification dedupe
- vitals PDF and doctor history PDF validity

Commands run:

```text
cd V:\Anisha\backend
.venv\Scripts\python.exe -m pytest tests -q
139 passed, 1 skipped, 19 warnings in 156.87s
```

```text
cd V:\Anisha\frontend
npm run build
pass
```

Live MySQL checks (`tests/test_clinical_workflow_mysql.py`) confirm migration columns/table present and dedupe rows have no duplicate `(user_id, dedupe_key)` pairs.
