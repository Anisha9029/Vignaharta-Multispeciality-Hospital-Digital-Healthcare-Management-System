# Exploratory Data Analysis — synthetic no-show dataset

> **Synthetic data notice:** every row in this workbook is generated from a seeded script and marked `is_synthetic=1`.
> It contains pseudonymous keys only and is **not** hospital patient data. It must not be used to report clinical or operational outcomes.

- Generated: 2026-11-30T14:01:08.183168Z
- Source workbook: `V:\Anisha\backend\app\ml\data\hospital_dataset.xlsx`
- Machine-readable results: `V:\Anisha\backend\app\ml\data\eda_summary.json`
- Rows × columns: **20000 × 20**
- Rows after documented cleaning: **20000**

## 1. Data dictionary

| Column | Type | Unit | Description |
| --- | --- | --- | --- |
| appointment_id | string | - | Synthetic appointment reference (APT000001…). |
| patient_key | string | - | Pseudonymous synthetic patient key; never a real patient ID. |
| booked_at | datetime | - | Synthetic booking timestamp. |
| slot_start | datetime | - | Synthetic appointment slot start. |
| department | category | - | Department used for the appointment. |
| doctor_id | string | - | Synthetic doctor identifier. |
| booking_lead_days | integer | days | Days between booking and appointment; negative values are intentionally injected dirt. |
| patient_history_count | integer | visits | Prior synthetic visits for this patient key. |
| previous_no_shows | integer | visits | Prior synthetic no-shows; signal feature, capped at history. |
| age | integer | years | Patient age; NaN and 250 are intentionally injected dirt. |
| gender | category | - | Synthetic demographic group used only for fairness review. |
| distance_band | category | - | NEAR / MEDIUM / FAR synthetic travel-distance band. |
| appointment_type | category | - | NEW or FOLLOW_UP. |
| reminder_sent | binary | 0/1 | Whether a synthetic reminder was sent. |
| same_hour_conflict | binary | 0/1 | Synthetic overlapping slot indicator. |
| day_of_week | category | - | Weekday of slot_start. |
| hour_bucket | category | - | MORNING / AFTERNOON / EVENING slot bucket. |
| month | integer | 1-12 | Calendar month of slot_start. |
| is_synthetic | binary | 0/1 | Always 1. This dataset is not derived from hospital records. |
| no_show | binary | 0/1 | Label: 1 = synthetic no-show, 0 = attended. |

## 2. Data quality and cleaning flags

| Check | Value |
| --- | --- |
| rows | 20000 |
| columns | 20 |
| pii_columns_found | [] |
| synthetic_rows | 20000 |
| age_missing | 781 |
| age_out_of_range | 400 |
| negative_booking_lead | 600 |
| unparseable_booked_at | 0 |
| unparseable_slot_start | 0 |
| slot_before_booking | 0 |
| invalid_target | 0 |

Documented cleaning actions (`app.ml.cleaning.clean`):

| Rule | Detail |
| --- | --- |
| age_outlier | 400 ages outside 0-110 set to NaN |
| lead_negative | 600 negative booking lead days set to NaN |
| fill_median_age | 1181 values |
| fill_median_booking_lead_days | 600 values |

PII columns found: **none**.
Rows with a synthetic marker: **20000 / 20000**.

## 3. Missing values

| Column | Missing |
| --- | --- |
| appointment_id | 0 |
| patient_key | 0 |
| booked_at | 0 |
| slot_start | 0 |
| department | 0 |
| doctor_id | 0 |
| booking_lead_days | 0 |
| patient_history_count | 0 |
| previous_no_shows | 0 |
| age | 781 |
| gender | 0 |
| distance_band | 0 |
| appointment_type | 0 |
| reminder_sent | 0 |
| same_hour_conflict | 0 |
| day_of_week | 0 |
| hour_bucket | 0 |
| month | 0 |
| is_synthetic | 0 |
| no_show | 0 |

## 4. Descriptive statistics (numeric columns)

| Column | Count | Mean | Std | Min | Median | Max |
| --- | --- | --- | --- | --- | --- | --- |
| booking_lead_days | 20000.0000 | 11.1701 | 12.0707 | -1.0000 | 7.0000 | 122.0000 |
| patient_history_count | 20000.0000 | 1.7968 | 1.3376 | 0.0000 | 2.0000 | 10.0000 |
| previous_no_shows | 20000.0000 | 0.6875 | 0.8798 | 0.0000 | 0.0000 | 6.0000 |
| age | 19219.0000 | 45.4780 | 34.5677 | 1.0000 | 42.0000 | 250.0000 |
| reminder_sent | 20000.0000 | 0.7195 | 0.4493 | 0.0000 | 1.0000 | 1.0000 |
| same_hour_conflict | 20000.0000 | 0.0467 | 0.2111 | 0.0000 | 0.0000 | 1.0000 |
| month | 20000.0000 | 6.5110 | 3.4530 | 1.0000 | 7.0000 | 12.0000 |
| is_synthetic | 20000.0000 | 1.0000 | 0.0000 | 1.0000 | 1.0000 | 1.0000 |
| no_show | 20000.0000 | 0.1872 | 0.3901 | 0.0000 | 0.0000 | 1.0000 |

## 5. Label balance

| no_show | Count | Percent |
| --- | --- | --- |
| 0 | 16256 | 81.2800 |
| 1 | 3744 | 18.7200 |

## 6. Duplicates

| Check | Count |
| --- | --- |
| full_rows | 0 |
| appointment_id | 0 |
| patient_key_slot | 0 |

## 7. Correlation matrix (numeric columns)

|  | booking_lead_days | patient_history_count | previous_no_shows | age | reminder_sent | same_hour_conflict | month | is_synthetic | no_show |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| booking_lead_days | 1.0000 | 0.0033 | 0.0050 | -0.0004 | -0.0145 | -0.0035 | 0.0051 | — | 0.3549 |
| patient_history_count | 0.0033 | 1.0000 | 0.5411 | -0.0089 | -0.0004 | -0.0025 | 0.0021 | — | 0.0236 |
| previous_no_shows | 0.0050 | 0.5411 | 1.0000 | -0.0039 | 0.0031 | -0.0005 | -0.0058 | — | 0.1715 |
| age | -0.0004 | -0.0089 | -0.0039 | 1.0000 | -0.0065 | -0.0039 | -0.0048 | — | 0.0069 |
| reminder_sent | -0.0145 | -0.0004 | 0.0031 | -0.0065 | 1.0000 | 0.0033 | 0.0054 | — | -0.1164 |
| same_hour_conflict | -0.0035 | -0.0025 | -0.0005 | -0.0039 | 0.0033 | 1.0000 | 0.0063 | — | 0.0486 |
| month | 0.0051 | 0.0021 | -0.0058 | -0.0048 | 0.0054 | 0.0063 | 1.0000 | — | -0.0048 |
| is_synthetic | — | — | — | — | — | — | — | — | — |
| no_show | 0.3549 | 0.0236 | 0.1715 | 0.0069 | -0.1164 | 0.0486 | -0.0048 | — | 1.0000 |

## 8. Visualizations

![class balance](eda/class_balance.png)
![no show by department](eda/no_show_by_department.png)
![age distribution](eda/age_distribution.png)
![lead time no show](eda/lead_time_no_show.png)
![correlation heatmap](eda/correlation_heatmap.png)

## 9. Interpretation and limits

- The dataset was built with an explicit latent risk signal (booking lead time, prior no-shows, reminders, distance, conflicts), so a model can learn from it; this is **synthetic signal**, not evidence about real patients.
- Injected dirt (missing ages, negative lead days and impossible ages) is intentional so the cleaning pipeline has measurable work.
- Fairness columns are synthetic demographic categories; any gap is a pipeline test, not a finding about hospital care.
- Do not use these metrics for staffing, clinical triage or patient communication. `docs/ML_PIPELINE.md` records the model card and limitations.
