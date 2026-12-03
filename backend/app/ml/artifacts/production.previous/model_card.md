# Model card — noshow-20261130-142041

> **Decision support only.** This model must never auto-cancel, reject or prioritise an appointment, and it is not a clinical device.

## Intended use
- Advisory no-show likelihood for hospital staff reviewing appointments.
- Global feature importances are model diagnostics, not case-specific causes.

## Data provenance
- Synthetic rows: **2000** from the seeded `app/ml/synthetic.py` generator.
- Verified labelled real rows included: **10** (pseudonymous, derived features only; no names, phone numbers or addresses).
- All rows pass `app.ml.cleaning.clean()` before the stratified train/test split.

## Preprocessing and algorithm
- One fitted scikit-learn `Pipeline`: derived features → median/constant imputation → one-hot encoding → RandomForestClassifier.
- The same fitted pipeline is persisted and reused at inference, eliminating train/serve skew.
- Random seed is fixed; preprocessing never sees the held-out labels.

## Holdout metrics

| Metric | Value |
| --- | --- |
| accuracy | 0.8085 |
| precision | 0.4571 |
| recall | 0.4507 |
| f1 | 0.4539 |
| roc_auc | 0.7492 |
| pr_auc | 0.4267 |
| n_rows | 2010 |
| positive_rate | 0.1766 |
| n_train_rows | 1608 |
| trained_at | 2026-11-30T14:20:41.299783Z |

## Baselines

| Model | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| majority_class | 0.8234 | 0.0000 | 0.0000 | 0.0000 |
| logistic_regression | 0.7065 | 0.3444 | 0.7324 | 0.4685 |

## Fairness review

| Column | Metric | Gap | Worse vs better group |
| --- | --- | --- | --- |
| gender | precision | 0.5000 | O vs F |
| gender | recall | 0.5294 | O vs F |
| age_group | precision | 0.4583 | 65+ vs 55-64 |
| age_group | recall | 0.7000 | 18-34 vs 0-17 |

Gaps are review signals only; a human must inspect the underlying data before acting.

## Evaluation charts

![confusion matrix](plots/confusion_matrix.png)
![roc curve](plots/roc_curve.png)
![precision recall curve](plots/precision_recall_curve.png)
![calibration](plots/calibration.png)

## Limitations and safeguards
- Synthetic signal is not evidence about real patients; treat all scores as provisional until verified outcomes accumulate.
- `MIN_NEW_RECORDS = 20` verified new labels are required for automatic retraining; admin force-retraining is audited.
- The last known-good production artifacts are backed up before promotion and restored if promotion fails.
- No prediction is written back to appointment status. See `docs/ML_PIPELINE.md` for the operating procedure.

## Machine-readable report
Complete curves, confusion matrix and importances are stored in `evaluation.json`.
