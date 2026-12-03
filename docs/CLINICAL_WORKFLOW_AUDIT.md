# Clinical Workflow Audit

_Date: 2026-12-01 · Scope: existing Vighnaharta HMS codebase (`V:\Anisha`)_
_Method: static inspection of backend routers/models/services + frontend routes, plus read-only
queries against the live MySQL `vmh_hms` database. No data was modified during the audit._

Legend: **COMPLETED** = works today and meets the requirement · **PARTIAL** = some pieces exist,
gaps noted · **MISSING** = not implemented · **BLOCKED** = needs user decision.

---

## 1. Data model

| Area | Status | Notes |
| --- | --- | --- |
| `Consultation` / `ConsultationDiagnosis` | PARTIAL | 1:1 with `appointment_id` (unique). Stores symptoms, observations, notes, treatment plan, follow-up, diagnosis text + child rows. Missing: symptom **duration**, explicit `advice` column, amendment/audit fields, attachment linkage. |
| `MedicalRecord` / `Diagnosis` | COMPLETED (legacy) | Kept in sync with each consultation. Both tables are written per visit, which is the source of duplicate-looking history. |
| `Vitals` | PARTIAL | Stores temperature, BP sys/dia, HR, SpO2, RR, weight/height/BMI, blood sugar, pain, notes, nurse (`recorded_by`), `doctor_id`, `assignment_id`, `is_abnormal`, `abnormal_reasons`, `recorded_at`. Missing `encounter_id`, edit snapshot + audit. |
| `NursingNote` | COMPLETED | Append-only nursing notes with patient/nurse/timestamp. |
| `CareInstruction` | COMPLETED | Doctor-authored instructions; read by patient + nurse. |
| `PatientAssignment` | COMPLETED | Nurse/doctor assignment with date/shift/status and overlap validation. |
| `MedicalReport` | COMPLETED | Secure upload/download with MIME/size/extension validation and per-patient authorization. Missing consultation linkage for attachments. |
| `Prescription` / `PrescriptionItem` | COMPLETED | Items include `instructions`; issued to pharmacy queue and billed. |

## 2. Consultation workflow

| Requirement | Status | Evidence / gap |
| --- | --- | --- |
| Capture patient info incl. allergies/conditions/history | PARTIAL | Summary endpoint returns profile + history; frontend shows allergies/chronic but not a dedicated history panel. |
| Symptoms + duration | PARTIAL | Symptoms captured; **duration missing**. |
| Observations, multiple diagnoses, notes, advice, follow-up | PARTIAL | All except a distinct `advice` field (reuses `treatment_plan`), no duration. |
| Prescriptions + item instructions | PARTIAL | Item `instructions` supported by DB/API but frontend never sends it. |
| Attachments | PARTIAL | Report upload works; not linked to the consultation/encounter. |
| Transactional save | MISSING | `_save_consultation` commits without an explicit try/rollback wrapper. |
| Idempotent completion | PARTIAL | Re-completion returns 409; prescription duplicate returns 409; drafts upsert. Diagnosis rows are only added once because re-completion is blocked, but there is no explicit guard against duplicate `Diagnosis` rows. |
| Draft never duplicates | COMPLETED | `_upsert_consultation` / `_save_medical_record` look up by appointment. |
| Completed consultation read-only + audit | PARTIAL | Completion is blocked from re-save, but there is no explicit amendment path with reason/audit. |

## 3. Doctor "My Patients"

| Requirement | Status | Notes |
| --- | --- | --- |
| Backend patient list | MISSING | No `/doctors/me/patients` endpoint. |
| Frontend My Patients page | MISSING | Route `/doctor/patients` renders `DoctorDashboard`, which only shows appointment tabs. Nav item exists but leads to the same page. |
| Separate doctor vs nurse data | PARTIAL | Vitals store `recorded_by` but no doctor-facing API exposes attribution. |

## 4. Nurse workflow

| Requirement | Status | Notes |
| --- | --- | --- |
| Assigned patients only | COMPLETED | `assert_can_access_patient` + assignment filter. |
| Vitals entry (all required fields) | COMPLETED | POST `/nurse/vitals`; abnormal gate returns 422 unless confirmed. |
| Append-only vitals history | COMPLETED | POST inserts a new row; no overwrite. |
| Vitals edit with original + audit | MISSING | No edit endpoint. |
| Cannot edit doctor data | COMPLETED | Nurse routes expose vitals/notes only. |
| Nursing care records PENDING/COMPLETED | MISSING | No model/API/UI. |
| Nurse report PDF | MISSING | — |

## 5. Doctor vital monitoring

| Requirement | Status | Notes |
| --- | --- | --- |
| Latest + history | MISSING (doctor-facing) | Nurse-only vitals endpoints exist. |
| Date-range filter, per-nurse attribution, comparison, trends | MISSING | — |
| Abnormal flags | PARTIAL | Stored and shown to nurses; doctor cannot query them. |
| PDF download | MISSING | — |

## 6. Alerts / thresholds / notifications

| Requirement | Status | Notes |
| --- | --- | --- |
| Configurable documented thresholds | MISSING | Hardcoded in `nurse_service.evaluate_abnormal`. |
| Flag + notify responsible doctor | COMPLETED | `record_vitals` notifies the responsible doctor. |
| Preserve actual values, no auto-diagnosis | COMPLETED | Values stored verbatim; reasons are descriptive only. |
| No duplicate notifications | MISSING | `notify()` always inserts; no dedupe key. |
| Refresh/query invalidation or polling | PARTIAL | AppShell polls notifications every 30s; other pages refresh manually. |

## 7. Patient medical history

| Requirement | Status | Notes |
| --- | --- | --- |
| Consultations / vitals / prescriptions / reports | PARTIAL | Separate endpoints exist; no single consolidated history view + PDF. |
| Nursing updates | MISSING | No patient-facing endpoint. |
| Role-appropriate PDFs | PARTIAL | Records, prescription, bill PDFs exist; no consultation / history / vitals PDF. |
| Strict patient isolation | COMPLETED | Patient endpoints scope by `_own_patient`; doctor/nurse use object-level auth. |

## 8. Report upload

COMPLETED. Allowlist `.pdf/.png/.jpg/.jpeg`, MIME + size checks, server-generated basename,
authenticated download only, no public static path, ownership enforced.

## 9. PDF theme

PARTIAL. Existing PDFs use teal header line only; no navy/teal/white theme, no footer with page
numbers, no consultation/vitals/nursing-care reports.

## 10. Duplicate data

- Live DB shows `diagnoses` grouped by `(patient_id, record_id=NULL, name)` with one name repeated
  **9×** (test/E2E rows). No duplicate `consultations`, `medical_records` per appointment, or
  `prescriptions` per appointment.
- There is **no duplicate-report** tooling. Requirement: produce a safe report and require approval
  before any destructive cleanup. **No data will be deleted automatically.**

## 11. Confirmed live counts (read-only)

`users=7`, `appointments=20`, `consultations=5`, `vitals=57`, `medical_reports=0`,
`patient_assignments=21`. Demo accounts: `admin`, `doctor1`, `doctor2`, `nurse1`, `nurse2`,
`pharma1`, `patient1`.

---

## Gap summary

1. Consultation: duration, explicit advice, attachments, transaction wrapper, amendment audit.
2. Doctor My Patients + doctor-facing vital monitoring (history, range, attribution, PDF).
3. Nursing care records (PENDING/COMPLETED) + nurse PDF.
4. Patient consolidated medical history + nursing updates + PDFs.
5. Configurable thresholds + notification de-duplication.
6. Professional PDF theme (navy/teal/white, footer, page numbers).
7. Safe duplicate report (no auto-delete).
8. 28 acceptance tests, documentation.

No blocker requires user approval at this stage; all items are additive and data-preserving.
