# ERD — Vighnaharta Multispeciality Hospital, Rahuri

Database: MySQL 8 / MariaDB 10.4 (InnoDB, `utf8mb4_unicode_ci`) — **35 application
tables** (+ `alembic_version`, Alembic's own bookkeeping table).
Schema is owned by **Alembic** (`backend/alembic/`). Never edit tables by hand;
change the SQLAlchemy models and generate a migration.

```
backend/alembic/versions/424b0635c8c5_initial_schema.py   # initial schema
```

Migrations are applied by `python -m app.db.migrate` (a thin wrapper around
Alembic that also handles pre-Alembic databases created with `create_all()`).

---

## 1. Entity relationship overview

```
                              ┌──────────────┐
                              │    users     │  (all roles share one table)
                              └──────┬───────┘
        ┌────────────┬──────────────┼──────────────┬──────────────┐
        │            │              │              │              │
  ┌─────▼─────┐┌─────▼─────┐  ┌─────▼────┐  ┌──────▼─────┐┌──────▼─────┐
  │ patients  ││  doctors  │  │  nurses  │  │ pharmacists││   admins   │
  └─────┬─────┘└─────┬─────┘  └─────┬────┘  └────────────┘└────────────┘
        │            │              │
        │      ┌─────▼──────┐       │
        │      │ departments │◄──────┘  head_doctor_id (circular, use_alter)
        │      └────────────┘
        │
   ┌────┴───────────────────────────────┬──────────────────────┐
   │                                    │                      │
┌──▼──────────────┐  ┌────────────────▼─────────┐  ┌──────────▼────────┐
│  appointments   │  │     medical_records       │  │  patient_        │
│ patient, doctor │◄─┤ patient, doctor, appt     │  │  assignments     │
│ department      │  └───────────┬────────────────┘  │ nurse, doctor    │
└──┬──────────────┘              │                   └───────────────────┘
   │                             │
   │              ┌──────────────┼───────────────┐
   │              │              │               │
┌──▼─────────┐┌───▼───────┐┌─────▼───────┐┌──────▼──────────┐
│ diagnoses  ││prescriptions│ care_        ││ medical_reports │
└────────────┘└───┬───────┘│ instructions│└─────────────────┘
                  │        └──────────────┘
           ┌──────▼───────────┐
           │ prescription_    │──► medicines ──► medicine_batches
           │ items            │
           └──────┬───────────┘
                  │
           ┌──────▼──────────────┐     ┌──────────────────────┐
           │ dispensing_records  │     │ inventory_transactions│
           └─────────────────────┘     └──────────────────────┘
```

---

## 2. Identity & access

| Table | Key columns | Purpose |
|---|---|---|
| `users` | `public_id` (USR-…), `username`, `email`, `mobile`, `password_hash`, `role`, `is_active`, `failed_login_attempts`, `locked_until` | One row per login, for every role |
| `refresh_tokens` | `user_id`, `token_hash`, `expires_at`, `revoked` | Hashed, rotated, revocable refresh tokens |
| `otp_codes` | `user_id`, `code_hash`, `purpose`, `expires_at`, `attempts`, `used` | 6-digit OTPs, 10-min expiry, max 5 attempts, single use |
| `id_counters` | `name` (unique), `value` | DB-backed counters for collision-safe public IDs |
| `audit_logs` | `user_id`, `user_role`, `action`, `entity`, `entity_id`, `ip_address`, `outcome`, `detail` | **Append-only** — no updates or deletes from app code |

`users.role` is an enum: `PATIENT`, `DOCTOR`, `NURSE`, `PHARMACIST`, `ADMIN`.

### Role profile tables

Each role profile has a **1:1** link to `users` via a unique `user_id`:

| Table | Public ID | Extra columns |
|---|---|---|
| `patients` | `patient_id` (`VMH-P-2026-000001`) | `date_of_birth`, `gender`, `blood_group`, `address`, `emergency_contact`, `allergies`, `chronic_conditions` |
| `doctors` | `doctor_id` (`VMH-D-000001`) | `department_id`, `specialization`, `experience_years`, `is_available` |
| `nurses` | `nurse_id` (`VMH-N-000001`) | `ward`, `shift` |
| `pharmacists` | `pharmacist_id` (`VMH-PH-000001`) | — |
| `admins` | `admin_id` (`VMH-A-000001`) | — |

---


## 3. Clinical entities

| Table | Key columns | Notes |
|---|---|---|
| `departments` | `name` (unique), `description`, `head_doctor_id`, `is_active` | `head_doctor_id → doctors.id` is a **circular FK** (see §7) |
| `doctor_schedules` | `doctor_id`, `weekday` (0=Monday), `start_time`, `end_time`, `slot_minutes`, `is_active` | Drives the bookable slots |
| `doctor_leaves` | `doctor_id`, `start_date`, `end_date`, `reason` | Excludes those dates from booking |
| `appointments` | `appointment_id` (`APT-YYYYMMDD-0001`), `patient_id`, `doctor_id`, `department_id`, `slot_start`, `status`, `reason`, `is_follow_up`, `checked_in_at`, `started_at`, `completed_at`, `cancelled_at` | **Unique `(doctor_id, slot_start)`** prevents double-booking |
| `medical_records` | `patient_id`, `appointment_id`, `doctor_id`, `symptoms`, `observations`, `doctor_notes`, `advice`, `follow_up_date`, `is_draft` | The clinical note |
| `diagnoses` | `patient_id`, `record_id`, `doctor_id`, `name`, `notes`, `diagnosed_on` | |
| `prescriptions` | `prescription_id` (`RX-YYYYMMDD-0001`), `patient_id`, `doctor_id`, `appointment_id`, `record_id`, `status`, `notes` | `status`: ISSUED / PARTIALLY_DISPENSED / DISPENSED / CANCELLED |
| `prescription_items` | `prescription_id` (CASCADE), `medicine_id`, `dosage`, `frequency`, `duration_days`, `quantity`, `instructions`, `quantity_dispensed` | |
| `vitals` | `patient_id`, `recorded_by`, `temperature_c`, `bp_systolic`, `bp_diastolic`, `heart_rate`, `spo2`, `respiratory_rate`, `weight_kg`, `height_cm`, `bmi`, `blood_sugar`, `pain_level`, `is_abnormal`, `abnormal_reasons`, `recorded_at` | BMI and the abnormal flags are computed server-side |
| `medical_reports` | `report_id` (`LAB-YYYYMMDD-0001`), `patient_id`, `uploaded_by`, `title`, `report_type`, `stored_path`, `mime_type`, `report_date` | Files live in `storage/uploads`, outside the web root |
| `nursing_notes` | `patient_id`, `nurse_id`, `note` | |
| `care_instructions` | `patient_id`, `doctor_id`, `instruction`, `is_done`, `done_at` | |
| `patient_assignments` | `patient_id`, `nurse_id`, `doctor_id`, `role`, `condition_status`, `condition_remarks` | **Unique `(patient_id, nurse_id, role)`** — drives nurse/doctor object-level access |

---

## 4. Pharmacy entities

| Table | Key columns | Notes |
|---|---|---|
| `medicines` | `name`, `generic_name`, `manufacturer`, `supplier`, `category`, `purchase_price`, `selling_price`, `minimum_stock_level`, `is_active` | |
| `medicine_batches` | `medicine_id`, `batch_no`, `quantity`, `mfg_date`, `expiry_date` | **Unique `(medicine_id, batch_no)`**; FEFO dispensing picks the earliest `expiry_date` |
| `inventory_transactions` | `medicine_id`, `batch_id`, `tx_type`, `quantity`, `reason`, `performed_by` | Append-only ledger: `received` / `dispensed` / `adjusted` / `expired` |
| `dispensing_records` | `prescription_id`, `medicine_id`, `batch_id`, `quantity`, `dispensed_by`, `dispensed_at` | Which batch satisfied which prescription line |

---

## 5. System & supporting entities

| Table | Key columns | Notes |
|---|---|---|

## 6. Public ID formats

Generated by `backend/app/core/ids.py` from the `id_counters` table.

| Entity | Format | Example |
|---|---|---|
| Patient | `VMH-P-{year}-{n:06d}` | `VMH-P-2026-000001` |
| Doctor | `VMH-D-{n:06d}` | `VMH-D-000001` |
| Nurse | `VMH-N-{n:06d}` | `VMH-N-000001` |
| Pharmacist | `VMH-PH-{n:06d}` | `VMH-PH-000001` |
| Admin | `VMH-A-{n:06d}` | `VMH-A-000001` |
| User | `USR-{n:08d}` | `USR-00000001` |
| Appointment | `APT-{YYYYMMDD}-{n:04d}` | `APT-20261021-0001` |
| Prescription | `RX-{YYYYMMDD}-{n:04d}` | `RX-20261021-0001` |
| Report | `LAB-{YYYYMMDD}-{n:04d}` | `LAB-20261021-0001` |

Counters are keyed per period: patient counters are per **year**, appointment /
prescription / report counters are per **day** (e.g. `appointment_20261021`).

### Race-safety (important)

`next_seq()` performs a **single atomic upsert**:

```sql
INSERT INTO id_counters (name, value) VALUES (:name, 1)
ON DUPLICATE KEY UPDATE value = value + 1
```

followed by a locking read of the value column inside the same transaction.
The upsert takes an exclusive InnoDB row lock held until the caller commits,
so concurrent writers are fully serialised and no sequence number is ever
skipped or issued twice.

> Do **not** replace this with `SELECT ... FOR UPDATE` on a possibly-missing
> row: a locking read cannot serialise writers over a row that does not exist
> yet, so two sessions can race on the INSERT. See
> `backend/tests/test_misc.py::test_ids_are_unique_when_counter_row_does_not_exist_yet`.

---

## 7. Circular foreign key

`departments.head_doctor_id → doctors.id` and `doctors.department_id → departments.id`
form a cycle. MySQL cannot create both constraints inline, so the department
side is declared with `use_alter=True`:

```python
head_doctor_id: Mapped[int | None] = mapped_column(
    ForeignKey("doctors.id", use_alter=True), nullable=True
)
```

Alembic therefore emits it as a deferred `ALTER TABLE` after both tables exist.
Removing `use_alter=True` makes `alembic upgrade` fail with
`errno 150 "Foreign key constraint is incorrectly formed"`.

---

## 8. Conventions

* Every table has an auto-increment `id` surrogate primary key.
* Every mutable entity has `created_at` / `updated_at` (`TimestampMixin`).
* Public IDs (`patient_id`, `doctor_id`, `appointment_id`, …) are unique and indexed.
* Clinical tables are never hard-deleted by the application; users with history
  are deactivated instead (admin `DELETE` returns `409 HAS_HISTORY`).
* `audit_logs` is append-only — no `UPDATE` or `DELETE` from application code.

| `system_settings` | `key` (unique), `value`, `group` | Hospital name, logo, phone, address, working hours, emergency number |
| `notifications` | `user_id`, `title`, `body`, `category`, `link`, `is_read` | |
| `dashboard_configs` | `user_id`, `widgets` (JSON) | Per-user dashboard layout |
| `chat_sessions` | `user_id`, `title`, `flagged_safety` | |
| `chat_messages` | `session_id` (CASCADE), `role`, `content`, `sources` (JSON), `feedback` | `feedback`: `up` / `down` |
| `ml_predictions` | `appointment_id` (unique), `model_version`, `probability`, `band`, `factors` (JSON) | `band`: Low / Medium / High |
| `model_registry` | `version` (unique), `task`, `metrics` (JSON), `status`, `trained_by` | `status`: `active` / `archived` |
| `data_quality_issues` | `source`, `row_ref`, `rule`, `detail` | Rows that failed a cleaning rule |

---
