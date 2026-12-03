# Clinical Reports and PDFs

This document covers nursing care records, report uploads, patient medical history, and role-specific PDF exports.

## Nursing Care Records

Nursing care records are nurse-authored workflow records stored in `nursing_care_records`.

Fields:

- `patient_id`, `nurse_id`, `doctor_id` (resolved from active assignment when available), `assignment_id`, `encounter_id`
- `care_details`, `notes`
- `status`: `PENDING` or `COMPLETED`
- `recorded_at`, `completed_at`, `created_at`

### API

- `POST /api/v1/nurse/care-records` - nurse only, patient must be assigned.
  - body: `patient_id`, `care_details`, optional `encounter_id`, `notes`, `status`
- `GET /api/v1/nurse/patients/{patient_id}/care-records` - nurse only, assignment-scoped.
- `POST /api/v1/nurse/care-records/{record_id}/complete` - nurse owner; idempotent guard returns 409 if already completed.
- `GET /api/v1/doctors/patients/{patient_id}/care-records` - doctor/admin; doctor must have patient access.
- `GET /api/v1/nurse/patients/{patient_id}/care-records/pdf` - nursing care PDF.

### Permissions

- Nurses can create/update completion for their own assigned-patient care records.
- Nurses cannot modify doctor diagnoses, doctor notes, prescriptions, or advice.
- Doctors can view care records in patient detail/history/timeline; they do not author nursing care records through this endpoint.
- Patients see patient-facing nursing updates through medical history/nursing updates endpoints.

## Medical Report Uploads / Attachments

Report upload endpoint (existing, preserved): `POST /api/v1/consultation/patients/{patient_id}/reports` (multipart).

Validation/handling:

- Accepted extensions/content types: PDF, PNG, JPG/JPEG.
- Max size: 10 MB.
- Stored under `backend/storage/medical_reports/<public_id>/<uuid>.<ext>`.
- Authenticated access only; no public static serving.
- Download endpoint checks role + patient-level authorization.

Consultation attachment linking:

- `ConsultationRequest.attachment_report_ids` accepts existing report IDs.
- On save, reports are loaded by `report_id` and `patient_id`; only matching patient-owned reports are linked.
- Linked report gets `consultation_id` and doctor attribution if missing.

## Patient Medical History

`GET /api/v1/patients/me/medical-history` returns self-scoped:

- `patient` profile
- `consultations` (symptoms, duration, observations, diagnosis, advice, doctor notes, follow-up, prescription id)
- `vitals`
- `prescriptions` with dispensed items
- `reports`
- `nursing_notes`
- `care_records`
- `nursing` updates
- `timeline` (consultation, vitals, nursing note, nursing care, report events)

Related endpoints:

- `GET /api/v1/patients/me/medical-history/pdf`
- `GET /api/v1/patients/me/consultations/{consultation_id}/pdf`
- `GET /api/v1/patients/me/nursing-updates`
- `GET /api/v1/patients/me/reports/{report_id}/download`

## Doctor Clinical History

- `GET /api/v1/doctors/patients/{patient_id}/history` - full clinical payload; separates doctor-authored consultation fields from nurse-authored notes/care/vitals attribution.
- `GET /api/v1/doctors/patients/{patient_id}/history/pdf`
- `GET /api/v1/consultation/patients/{patient_id}/consultations/{consultation_id}/pdf`

## PDF Exports

All clinical PDFs are generated through `backend/app/pdf/generator.py` using a consistent theme:

- Navy/teal/white palette
- Hospital header band, report subtitle, generated timestamp
- Metadata key-value table
- Section cards and wrapped table cells for long clinical text
- Footer: confidentiality notice + `Page X of Y`
- A4/letter-friendly margins, repeatable table headers, no fabricated signatures

| PDF | Endpoint | Roles |
|---|---|---|
| Consultation summary | `/api/v1/consultation/patients/{pid}/consultations/{cid}/pdf` | Doctor/Admin (patient access enforced) |
| Patient consultation summary | `/api/v1/patients/me/consultations/{cid}/pdf` | Patient (self) |
| Patient medical history | `/api/v1/patients/me/medical-history/pdf` | Patient (self) |
| Doctor patient medical history | `/api/v1/doctors/patients/{pid}/history/pdf` | Doctor/Admin with patient access |
| Doctor vitals report | `/api/v1/doctors/patients/{pid}/vitals/pdf` | Doctor/Admin with patient access |
| Nursing care report | `/api/v1/nurse/patients/{pid}/care-records/pdf` | Nurse assigned/Admin |

## Duplicate Clinical History

- `GET /api/v1/admin/clinical-duplicates` is read-only.
- It reports duplicate diagnosis names, repeated prescriptions per appointment, and repeated consultation rows per appointment/patient/doctor.
- Response includes `read_only`, `destructive_action_taken=false`, `requires_user_approval_for_cleanup=true`.
- No automatic cleanup or deletion is performed.

## Test Evidence

Covered by `tests/test_clinical_workflow.py` and `tests/test_clinical_workflow_mysql.py`:

- nursing care create/list/complete/idempotent completion
- nurse assignment RBAC for care records
- doctor visibility of care records
- patient history scoping
- consultation and medical history PDFs return valid `%PDF`
- nursing care PDF returns valid `%PDF`
- duplicate report endpoint is read-only
- live MySQL schema contains `nursing_care_records`, `medical_reports.consultation_id`

Full backend suite: **139 passed, 1 skipped** (real MySQL). Frontend build: **pass**.
