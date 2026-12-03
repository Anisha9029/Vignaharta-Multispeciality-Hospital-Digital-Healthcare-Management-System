# DATA SCIENCE AND ANALYTICS SPEC

Workflow (matches the flowchart):
Healthcare Data Collection -> Data Processing & Cleaning -> Data Preprocessing -> Random Forest ML -> Predictions & Insights -> Statistical Graphs & Interactive Dashboard -> Improved Decision Making

## 1. Approved ML task
Primary: **Appointment no-show prediction** (binary classification).
Secondary (implement if time permits, same pipeline): **Patient risk classification** (Low / Medium / High) from vitals and history.
Both are decision support only.

## 2. Data collection
- Source: the live MySQL DB, via a read-only analytics service that extracts authorized tables: patients (age, gender, registration date), appointments, diagnoses, vitals, prescriptions, pharmacy transactions, departments.
- Never export names, mobile numbers or addresses into ML datasets. Use pseudonymous patient keys and derived features only.
- Because a new hospital has little history, ship `ml/synthetic.py`: a reproducible generator (seeded) producing at least 20,000 realistic appointments over 24 months with: age 0-95 with realistic distribution, gender, department mix, doctor, booking lead time, day of week, hour, previous visits, previous no-shows, distance band, appointment type (new/follow-up), reminder sent, weather-free. Build in realistic signal (e.g., longer lead time, more past no-shows, younger age, and Monday/late slots increase no-show probability) plus noise, about 15-25% no-show rate, so the model has something real to learn. Mark synthetic rows with `is_synthetic=1` and let admins switch between synthetic / real / both for training. Show a clear "Trained on synthetic data" banner while real data is below a threshold (default 2,000 completed appointments).

## 3. Cleaning (module `cleaning.py`, fully unit-tested)
- Duplicate removal (exact and near-duplicate appointments: same patient, doctor, slot).
- Missing values: numeric -> median (by department where sensible), categorical -> "Unknown"; drop rows missing the target. Record counts of what was imputed.
- Invalid data detection: age outside 0-120, appointment before registration, impossible vitals (e.g., SpO2 > 100, HR < 20 or > 250, BP systolic < 50 or > 300, temperature < 30 or > 45 C), negative quantities/prices. Quarantine invalid rows into a `data_quality_issues` table with a reason instead of silently dropping.
- Validation report object: rows in/out, duplicates removed, imputed counts, invalid counts by rule. Show it on the admin ML page.

## 4. Preprocessing and features (module `features.py`)
- Features: age, age_group, gender, department, doctor_id (target-encoded or dropped if sparse), lead_time_days, day_of_week, hour_bucket, month, is_follow_up, previous_visits, previous_no_shows, no_show_rate_history, reminder_sent, days_since_last_visit.
- Encoding: OneHot for low-cardinality categoricals, ordinal for age_group. Scaling: StandardScaler where used (RF doesn't require it, but keep a single sklearn `ColumnTransformer` Pipeline so training and serving are identical).
- Feature selection: drop near-constant and highly correlated (>0.95) features, then report RF feature importances and permutation importance.
- Avoid leakage: build historical features using only data BEFORE each appointment date. Split by TIME (train on older 80%, test on newest 20%), not randomly. Test this.

## 5. Model (module `train.py`)
- `RandomForestClassifier` inside a sklearn Pipeline. Hyperparameter search with `RandomizedSearchCV` + stratified time-aware CV over n_estimators, max_depth, min_samples_leaf, max_features, class_weight (balanced / balanced_subsample).
- Optional probability calibration (`CalibratedClassifierCV`) and a tuned decision threshold chosen on validation (default maximizing F1; the admin can adjust).
- Save with joblib to `ml/artifacts/<version>/` containing: model.joblib, metrics.json, feature_importance.json, confusion_matrix.json, roc_curve.json, data_quality_report.json, training_config.json (seed, data window, row counts, synthetic flag), `MODEL_CARD.md` (purpose, data, metrics, limits, fairness checks, intended use = decision support only).
- Versioning: keep the last 5 versions; a `model_registry` table tracks version, date, metrics, status (active/archived), trained_by. Admin can retrain and roll back from the UI (audit logged).

## 6. Evaluation (module `evaluate.py`)
Report on the held-out test set: Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix, ROC curve points, calibration curve, feature importances. Add a baseline (majority class and a logistic regression) for comparison. Add a fairness check: recall and precision by gender and age group, flagging gaps above 10 points. Fix random seeds for reproducibility.

## 7. Predictions and insights
- Endpoint scores upcoming appointments: `no_show_probability` (0-1), band (Low <0.3, Medium 0.3-0.6, High >0.6, configurable), and top 3 contributing factors in plain language ("Long booking lead time", "2 previous no-shows").
- Store results in `ml_predictions` (appointment_id, model_version, probability, band, factors, created_at). Re-score nightly with a local scheduler (APScheduler) and on-demand.
- Use of results (decision support): admin and doctors see risk bands for their authorized appointments; admin sees an "Overbooking / reminder suggestions" insight list (for example, "High-risk slots tomorrow: send reminder calls"). Patients NEVER see their own risk score.
- Every screen showing predictions includes: "Decision-support information only. It does not replace professional medical judgment."

## 8. Analytics layer and dashboard APIs
- Build SQL views or service queries for each chart (do not compute heavy stats in the browser). Endpoints return chart-ready JSON.
- Charts: patient trends, age/gender distribution, department-wise patients, appointments (daily/weekly/monthly), appointment status, doctor statistics, pharmacy stock, medicine consumption, service utilization, ML results (confusion matrix heatmap, ROC curve, feature-importance bar, risk-band distribution, predicted vs actual no-show by week).
- Global filters: date range, department, doctor, gender, age group, appointment status. All charts on a page react to the same filter state (URL query params so views are shareable).
- Statistical summaries beyond charts: mean/median/std of waiting and lead times, week-over-week and month-over-month change, correlation heatmap of numeric features, simple trend direction with percent change. Each chart card has Download CSV, and the page has "Export analytics PDF".
- Role scoping: admin sees all; doctor sees only their own patients/appointments; others see no analytics page.
- Cache heavy queries for 5 minutes (in-process). Add indexes for the filter columns.

## 9. Testing requirements
Unit tests for each cleaning rule, time-split leakage test, pipeline round-trip (train -> save -> load -> predict gives identical output), metric sanity (AUC > 0.70 on synthetic data), endpoint RBAC tests, and an analytics-query test with a tiny fixture dataset where the expected numbers are known.

