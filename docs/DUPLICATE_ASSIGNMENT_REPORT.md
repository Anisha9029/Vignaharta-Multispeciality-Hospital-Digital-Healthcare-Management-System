# Duplicate Patient Assignment Report

## Scope
Live MySQL database `vmh_hms`, table `patient_assignments`, inspected 2026-12-01. **No records were deleted or modified.**

## Findings (patient_id=3, VMH-P-2026-000020 / Patient 1)

| ID | Patient | Nurse | Doctor | Role | Status | Date | Start | End | Shift | Assessment |
|---:|---:|---|---:|---|---|---|---|---|---|---|
| 12 | 3 | nurse1 (id 3) | None | NURSE | Active | None | None | None | None | Legacy/general assignment; not obviously duplicate of dated rows. |
| 13 | 3 | None | doctor 4 | DOCTOR | Active | None | None | None | None | Doctor assignment; keep. |
| 14-22 | 3 | nurse1 | doctor 4 | NURSE | Cancelled | 2026-11-29 | None | None | Morning | Repeated cancelled rows; likely historical duplicates but **cancelled** - harmless, keep for audit unless approved. |
| 23 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-29 | 21:13 | 23:13 | Night | Distinct time window. |
| 24 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-12-07 | 06:00 | 06:20 | Morning | Distinct slot. |
| 25 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-12-07 | 06:20 | 06:40 | Morning | Distinct slot. |
| 26 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | **Potential duplicate** with 27,29,30,32 (same patient/nurse/doctor/date/shift, no time). |
| 27 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | **Potential duplicate**. |
| 28 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-12-07 | 06:40 | 07:00 | Morning | Distinct slot. |
| 29 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | **Potential duplicate**. |
| 30 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | **Potential duplicate**. |
| 31 | 3 | nurse2 (id 4) | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | Distinct nurse; not duplicate of nurse1 rows. |
| 32 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-11-30 | None | None | Morning | **Potential duplicate**. |
| 33 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-12-01 | None | None | Morning | **Potential duplicate** with 34? 34 has specific time; 33 has no time - review. |
| 34 | 3 | nurse1 | doctor 4 | NURSE | Active | 2026-12-01 | 07:20 | 07:40 | Morning | Specific slot; keep. |
| 35 | 3 | nurse2 | doctor 4 | NURSE | Active | 2026-12-01 | None | None | Morning | Distinct nurse. |
| 36 | 3 | nurse1 | doctor 5 | NURSE | Active | 2026-12-02 | 06:00 | 06:20 | Morning | Distinct doctor/slot; keep. |
| 37 | 3 | nurse2 | doctor 5 | NURSE | Active | 2026-12-01 | None | None | Morning | Distinct nurse/doctor/date combo vs 35? same nurse2+doctor5? 35 is doctor4, 37 doctor5 - different. |

## Risk
- Duplicate active rows can inflate assignment lists and create confusing nurse workload. The doctor My Patients API now dedupes nurses by nurse id in response; nurse dashboard may still show repeated assignment rows.
- Deleting rows referenced by vitals/care records/audit could break referential integrity or history.

## Safe cleanup plan (REQUIRES USER APPROVAL - DO NOT RUN AUTOMATICALLY)
1. **Backup** `patient_assignments` and dependent tables (`vitals`, `nursing_care_records`, `nursing_notes` references if any) before any change.
2. **Do not hard-delete** active/cancelled historical rows initially. Prefer soft resolution:
   - For clear duplicates (same patient, nurse, doctor, date, shift, null start/end, Active): keep the lowest ID as canonical; mark others `Cancelled` or add a `deduped_into_assignment_id` note only if schema supports it. Current schema has no such column; safest is status update to Cancelled with audit note.
3. **Candidate groups for review**:
   - Group A: 26,27,29,30,32 - keep 26, cancel 27/29/30/32 after confirming no vitals/care records reference them.
   - Group B: 33 vs 34 - keep 34 (has time), review 33 for references before cancelling.
4. **Pre-check per candidate**: `SELECT id FROM vitals WHERE assignment_id=?; SELECT id FROM nursing_care_records WHERE assignment_id=?;`
5. **Apply in transaction** with audit log entries; verify nurse/doctor dashboards after each group.
6. **Do not touch** rows with distinct time windows, distinct nurses, distinct doctors, or rows referenced by clinical records.

## Recommended code guard (safe, non-destructive)
Add unique/guard logic for new assignments: prevent creating active duplicate assignment for same patient+nurse+doctor+date+shift when an overlapping/identical active row exists. This prevents recurrence without modifying historical data.