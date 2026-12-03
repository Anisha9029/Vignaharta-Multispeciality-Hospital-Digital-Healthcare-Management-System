# API Reference — Vighnaharta Multispeciality Hospital, Rahuri

Base URL (local): `http://127.0.0.1:8000`
API prefix: `/api/v1`
Interactive docs: `http://127.0.0.1:8000/docs` (enabled when `DEBUG=true`)

---

## 1. Conventions

### 1.1 Authentication

All endpoints except the ones marked **Public** require a bearer token:

```
Authorization: Bearer <access_token>
```

Tokens come from `POST /api/v1/auth/login`:

```json
{
  "access_token": "<jwt, 15 min>",
  "refresh_token": "<opaque, 7 days, rotated on refresh>",
  "token_type": "bearer",
  "user": { "public_id": "USR-00000001", "username": "admin1", "role": "ADMIN" }
}
```

Use `POST /api/v1/auth/refresh` with the refresh token to get a new pair.
The refresh token is **rotated**: the old one is revoked on every refresh.
`POST /api/v1/auth/logout` revokes it immediately.

**Login request**

```json
{ "identifier": "admin", "password": "<current-password>" }
```

Failed logins are counted on the account; after `LOGIN_MAX_ATTEMPTS` (default 5)
the account is locked for `LOGIN_LOCKOUT_MINUTES` (default 15). Every attempt
(success or failure) is written to the audit log.

### 1.2 Error format

Every error uses the same envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Please check the highlighted fields.",
    "request_id": "9f2c1a7b3d4e5f60",
    "details": []
  }
}
```

| Status | Meaning |
|---|---|
| `400` | Malformed request |
| `401` | Missing / invalid / expired token |
| `403` | Authenticated but not allowed (role or object-level check failed) |
| `404` | Not found — also used to avoid leaking that a record exists |
| `409` | Conflict (duplicate username, user has history, slot taken) |
| `422` | Pydantic validation failure (`details` lists up to 5 problems) |
| `429` | Rate limited (login lockout) |
| `500` | Unhandled server error |

### 1.3 Pagination / search / sort

| Param | Type | Notes |
|---|---|---|
| `page` | int | 1-based, default `1` |
| `page_size` | int | Rows per page, default `20`, max `100` |
| `search` | string | Free-text match on the main identifier/name |
| `sort` | string | Field name, e.g. `created_at` |
| `order` | string | `asc` \| `desc` (default `desc`) |

Responses are shaped as `{ "items": [], "total": 42, "page": 1, "page_size": 20 }`.

### 1.4 RBAC summary

| Role | Scope |
|---|---|
| `PATIENT` | Only their own profile, records, prescriptions, vitals, reports, care instructions and appointments |
| `DOCTOR` | Patients they have an appointment / assignment relationship with |
| `NURSE` | Only assigned patients |
| `PHARMACIST` | Prescriptions and inventory — **no clinical notes** |
| `ADMIN` | Everything |

RBAC is enforced **server-side** on every endpoint via `require_roles(...)`
plus object-level checks (`can_access_patient`). Hiding a button in the UI
is never the security boundary.

---

## 2. Health

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Liveness probe → `{"status":"ok","service":"vmh-hms-backend","version":"1.0.0"}` |
| `GET` | `/api/v1/health/llm` | Public | Reports the rule-based chatbot driver status (`driver: rule_based`) |

---

## 3. Auth — `/api/v1/auth`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/login` | Public | Sign in with `identifier` (username, email or mobile) + `password` |
| `POST` | `/refresh` | Public | Exchange a refresh token for a new token pair |
| `POST` | `/logout` | Public | Revoke the supplied refresh token |
| `POST` | `/forgot-password` | Public | Start the OTP password-reset flow (6 digits, 10-min expiry, max 5 attempts) |
| `POST` | `/verify-otp` | Public | Verify the OTP and obtain a reset token |
| `POST` | `/reset-password` | Public | Set a new password using the reset token |
| `POST` | `/register/patient` | Public | Patient self-registration (creates patient profile + ID) |
| `GET` | `/me` | Any | The current user's profile |

**Register patient request**

```json
{
  "username": "ravi.patient",
  "email": "ravi@example.com",
  "mobile": "9876543210",
  "password": "<a-policy-compliant-password>",
  "full_name": "Ravi Kumar",
  "date_of_birth": "1990-05-12",
  "gender": "Male",
  "blood_group": "O+",
  "address": "Rahuri",
  "emergency_contact": "9876543211"
}
```

Password policy: minimum 8 characters with at least one uppercase, one
lowercase, one digit and one symbol.


## 4. Patients — `/api/v1/patients`

All endpoints are `PATIENT`-only and always scoped to the caller's own record.

| Method | Path | Description |
|---|---|---|
| `GET` | `/me/profile` | Own demographic profile |
| `GET` | `/me/records` | Own medical records |
| `GET` | `/me/prescriptions` | Own prescriptions |
| `GET` | `/me/vitals` | Own vitals history |
| `GET` | `/me/reports` | Own uploaded report metadata |
| `GET` | `/me/care-instructions` | Own care instructions |
| `GET` | `/{patient_id}/records-pdf` | Download own records as PDF (`application/pdf`) |

`/{patient_id}` is additionally checked against the caller's own patient id —
requesting another patient's PDF returns `403` (or `404`).

---

## 5. Appointments — `/api/v1/appointments`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/doctors/{doctor_id}/slots` | Any | Bookable slots for a doctor on a date |
| `POST` | `/` | Patient | Book an appointment → `201` |
| `GET` | `/my` | Patient | The caller's appointments |
| `GET` | `/doctor/today` | Doctor | Today's list for the signed-in doctor |
| `POST` | `/{appointment_id}/status` | Doctor/Admin | Update status (`CHECKED_IN`, `IN_CONSULTATION`, `COMPLETED`, `CANCELLED`, `NO_SHOW`) |

**Book request**

```json
{
  "doctor_id": 3,
  "department_id": 2,
  "slot_start": "2026-10-21T10:20:00",
  "reason": "Chest pain since 3 days"
}
```

A unique constraint on `(doctor_id, slot_start)` prevents double-booking;
a conflicting request returns `409`.

---

## 6. Consultation — `/api/v1/consultation`

Doctor-only. Object-level access requires an appointment or assignment with
the patient.

| Method | Path | Description |
|---|---|---|
| `GET` | `/patients/{patient_id}/summary` | Patient summary (profile, vitals, records, allergies) |
| `GET` | `/appointments/{appointment_id}/summary` | Summary for one appointment |
| `POST` | `/appointments/{appointment_id}/notes` | Save consultation notes → creates/updates the medical record |
| `POST` | `/patients/{patient_id}/care-instructions` | Add a care instruction for the patient |

---

## 7. Nurse — `/api/v1/nurse`

Nurse-only, and restricted to **assigned** patients.

| Method | Path | Description |
|---|---|---|
| `GET` | `/assignments` | Patients assigned to the signed-in nurse |
| `POST` | `/vitals` | Record vitals → `201`; abnormal values are flagged automatically |
| `GET` | `/patients/{patient_id}/vitals` | Vitals history for an assigned patient |
| `POST` | `/patients/{patient_id}/notes` | Add a nursing note |
| `POST` | `/patients/{patient_id}/condition` | Update the patient's condition status |
| `POST` | `/care-instructions/{instruction_id}/done` | Mark a care instruction as done |

**Vitals request**

```json
{
  "patient_id": 5,
  "temperature_c": 38.5,
  "bp_systolic": 130,
  "bp_diastolic": 85,
  "heart_rate": 92,
  "spo2": 97,
  "respiratory_rate": 18,
  "weight_kg": 68,
  "height_cm": 172,
  "blood_sugar": 110,
  "pain_level": 3
}
```

BMI and the `is_abnormal` / `abnormal_reasons` flags are computed server-side.

---

## 8. Pharmacy — `/api/v1/pharmacy`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/medicines-list` | Doctor, Pharmacist, Admin | Minimal catalogue (id + name) for prescribing |
| `GET` | `/queue` | Pharmacist, Admin | Prescriptions waiting to be dispensed |
| `GET` | `/prescriptions/{prescription_id}` | Pharmacist, Admin | Prescription detail (medicines, batches) |
| `POST` | `/dispense` | Pharmacist, Admin | Dispense against a prescription — FEFO, one transaction |
| `GET` | `/inventory` | Pharmacist, Admin | Stock levels per medicine and batch |
| `GET` | `/alerts` | Pharmacist, Admin | Low-stock and expiry alerts |
| `POST` | `/receive-stock` | Pharmacist | Receive new stock (creates/updates batches) → `201` |

Pharmacists can read prescriptions but **never** clinical notes.

---

## 9. Doctors — `/api/v1/doctors`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | Any | List doctors (optionally filtered by department) |

---

## 10. Notifications — `/api/v1/notifications`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | Any | The caller's notifications (unread first) |
| `POST` | `/mark-read` | Any | Mark notifications as read |

---

## 11. Admin — `/api/v1/admin`

Admin-only.

| Method | Path | Description |
|---|---|---|
| `GET` | `/kpi` | Dashboard KPIs (today's appointments, admissions, revenue, occupancy) |
| `GET` | `/users` | List users with pagination, search and role filter |
| `POST` | `/users` | Create a user (any role) and their profile |
| `POST` | `/users/{user_id}/toggle-active` | Activate / deactivate an account |
| `POST` | `/users/{user_id}/reset-password` | Reset a user's password |
| `DELETE` | `/users/{user_id}` | Delete a user **only if they have no history** — otherwise `409 HAS_HISTORY` |
| `GET` | `/departments` | List departments |
| `POST` | `/departments` | Create a department → `201` |
| `GET` | `/doctors` | Doctors with their departments |
| `GET` | `/settings` | System settings (hospital name, logo, phone, address, hours, emergency number) |
| `PUT` | `/settings` | Update system settings (audited) |
| `GET` | `/audit-logs` | Paginated audit log viewer |

Deleting your own account returns `409 SELF`.

---

## 12. Scheduling — `/api/v1/admin`, `/api/v1/staff`, `/api/v1/nurse`

Admin-only endpoints under `/admin` manage shift settings, doctor/nurse
schedules and leave, hospital holidays, the combined calendar and nurse
eligibility. Leave and holiday records are kept as history when deactivated;
only active records block slot generation.

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/staff/my-schedule` | Doctor, Nurse | The caller's own leave records plus hospital holidays |
| `GET` | `/nurse/my-schedule` | Nurse | Assigned shift, weekly schedule, leave and today's leave status |
| `GET` | `/admin/shift-settings` | Admin | Current shift configuration |
| `GET` | `/admin/doctor-schedules` | Admin | Doctor weekly schedules (CRUD: `POST`, `PUT /{id}`, `DELETE /{id}`) |
| `GET` | `/admin/doctor-leaves` | Admin | Doctor leave history (same CRUD pattern) |
| `GET` | `/admin/nurse-schedules` | Admin | Nurse weekly schedules (same CRUD pattern) |
| `GET` | `/admin/nurse-leaves` | Admin | Nurse leave history (same CRUD pattern) |
| `GET` | `/admin/holidays` | Admin | Hospital holidays (same CRUD pattern) |
| `GET` | `/admin/calendar?start=...&end=...` | Admin | Combined schedule/leave/holiday calendar |
| `GET` | `/admin/nurse-eligibility?start=...&end=...` | Admin, Doctor | Nurses whose working hours overlap a care period |

`GET /api/v1/staff/my-schedule` returns:
`{"role":"DOCTOR","staff_id":"DOC-0001","leaves":[...],"holidays":[...]}`.
It is scoped to the signed-in staff member and never exposes another
clinician's leave records.

---

## 13. Analytics — `/api/v1/analytics`

Admin-only. Every endpoint accepts a `days` window.

| Method | Path | Description |
|---|---|---|
| `GET` | `/appointments-timeseries` | Appointments per day |
| `GET` | `/department-load` | Load per department |
| `GET` | `/top-diagnoses` | Most common diagnoses |
| `GET` | `/no-show-rate` | No-show rate over time |
| `GET` | `/abnormal-vitals-heat` | Abnormal vitals heatmap |
| `GET` | `/appointments/export` | CSV export (`text/csv`) |

---

## 14. ML — `/api/v1/ml`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/train` | Admin | Retrain the model (audited) |
| `GET` | `/status` | Admin | Training status and the model registry |
| `POST` | `/predict/{appointment_id}` | Admin, Doctor | Predict the no-show risk for an appointment |
| `GET` | `/active` | Any | The active model's metrics and feature names |

> **Decision support only.** Predictions are informational and are never a
> clinical decision. The UI shows this disclaimer wherever a prediction appears.

---

## 15. Chatbot — `/api/v1/chatbot`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/message` | Patient | Ask the rule-based hospital assistant (guardrails → real patient data) |
| `POST` | `/feedback` | Any | Thumb up/down on an answer |
| `GET` | `/history` | Any | The caller's chat history |

The chatbot **never** diagnoses, prescribes, changes a prescription or makes
clinical decisions, and only ever returns the caller's own authorised data.
For emergency symptoms it directs the user to emergency care first.

---

## 16. Audit events

The append-only `audit_logs` table records: login, logout, failed login,
patient-record access, diagnosis create/update, prescription create, report
upload/download, dispensing, inventory change, user-management actions, role
changes, settings changes and ML retrains. Each row stores the user, role,
action, entity, entity id, IP address, timestamp and outcome.

Passwords, tokens, OTPs and full medical content are never written to the log.
