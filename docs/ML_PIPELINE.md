# Machine Learning Pipeline

## Overview

The approved ML task is **appointment no-show prediction**, a binary decision-support score. It never cancels, rejects, reorders or clinically prioritises an appointment. Staff must review every score.

Workflow:

```text
synthetic / verified labelled source
        -> cleaning (app.ml.cleaning.clean)
        -> fitted sklearn Pipeline (derived features, imputation, one-hot, RandomForest)
        -> stratified train/test split
        -> evaluation (metrics, baselines, fairness, curves)
        -> plots + model card
        -> guarded promotion with last-good backup
        -> on-demand inference from doctor/admin appointment views
```

## Data provenance

- `backend/app/ml/synthetic.py` produces a seeded, de-identified dataset. `backend/app/ml/data/hospital_dataset.xlsx` is generated from it and documented in `docs/EDA_REPORT.md`.
- The workbook contains pseudonymous keys and derived features only. Names, mobile numbers, addresses, emails and dates of birth are never exported.
- Verified real outcomes are read from `ml_labelled_records` by `app/services/ml_training_service.py`. Only derived features are used and every real row is marked `is_synthetic=0`.
- All training rows pass through `clean()` before splitting. Missing or impossible values are handled with documented rules and an `issues` log.

## Files and artifacts

| Path | Purpose |
| --- | --- |
| `app/ml/pipeline.py` | Single `Pipeline`/`ColumnTransformer` shared by training and inference |
| `app/ml/train.py` | Cleaning, split, fit, evaluate, versioned artifacts, guarded promotion |
| `app/ml/evaluate.py` | Holdout metrics, baselines, fairness, ROC/PR/calibration curves |
| `app/ml/plots.py` | PNG charts and Markdown model card |
| `app/ml/predict.py` | Loads the persisted fitted pipeline and scores real appointment context |
| `app/services/ml_training_service.py` | Verified-label counter and de-identified real training frame |
| `app/ml/artifacts/production/` | Currently promoted model, metrics, evaluation, card and plots |
| `app/ml/artifacts/production.previous/` | Last known-good backup restored on failed promotion |
| `docs/EDA_REPORT.md` | Reproducible EDA with data dictionary and quality flags |

`POST /ml/train` writes a versioned artifact directory, validates every file, and only then replaces `production/`. If validation fails, `production.previous/` is restored automatically.

## Reproducible workflow

From `backend/`:

```powershell
# 1. Regenerate the synthetic workbook and EDA report
& '.\.venv\Scripts\python.exe' -m scripts.eda

# 2. Run ML tests
& '.\.venv\Scripts\python.exe' -m pytest -q tests/test_ml.py tests/test_phase_g.py tests/test_phase_h.py
```

The admin UI (`/admin/ml-analysis`) shows pending verified labels, the retraining threshold, the last training run, downloadable plots, the model card, PDF and CSV reports.

## Guarded retraining

- `MIN_NEW_RECORDS` is configured by `ML_MIN_NEW_RECORDS` (default **20**).
- `POST /ml/train` succeeds automatically only when at least 20 verified, uncounted labelled outcomes are pending.
- Otherwise it returns HTTP 409 `INSUFFICIENT_LABELLED_RECORDS` with the pending count and required threshold.
- An administrator may explicitly call `POST /ml/train?force=true` to rebuild from synthetic data. This is recorded as reason `admin_force` and is audit-logged.
- After a successful promoted run, included labels are marked `counted=True` with their `training_run_id`, so the same outcomes are not double-counted.
- Failed runs are stored in `model_training_runs` with an error, and the previous good model stays active.

## Evaluation and reporting

`evaluation.json` contains accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, thinned ROC and precision-recall curves, calibration, feature importances, majority-class and logistic-regression baselines, and fairness gaps by synthetic gender and age group. Fairness flags are review signals, not proof of discrimination.

The generated `model_card.md` records data provenance, intended use, metrics, baselines, fairness review, charts and limitations. It is served from `GET /ml/model-card` (admin only), alongside strictly allowlisted PNG plots at `GET /ml/plots/{filename}`.

## Known limitations

- The shipped model is trained predominantly on synthetic patterns; it is not validated clinical or operational evidence.
- Real labelled outcomes accumulate only through verified appointment outcomes; no outcome is fabricated to reach the retraining threshold.
- Global feature importances are diagnostic, not case-specific causal explanations.
- `ML_MIN_NEW_RECORDS` guards retraining but does not by itself prove model quality. Compare holdout metrics with the majority baseline before promoting; the admin UI exposes both.
- Scores are advisory and are never written back to appointment status automatically.
