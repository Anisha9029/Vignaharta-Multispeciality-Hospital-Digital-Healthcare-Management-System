"""Model evaluation: held-out metrics, baselines, calibration and fairness.

Implements section 6 of ``docs/DATA_SCIENCE_SPEC.md``:

* Accuracy / Precision / Recall / F1 / ROC-AUC / PR-AUC
* Confusion matrix, ROC curve points and a calibration (reliability) curve
* Feature importances
* Baselines for comparison: majority class and logistic regression
* A fairness check on recall and precision by gender and age group, flagging
  any gap larger than ``FAIRNESS_GAP_THRESHOLD`` (10 points)

All randomness is seeded so the report is reproducible.

> Evaluation output is **decision support** for hospital staff. It is never a
> clinical decision and never a substitute for professional judgement.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.core.config import settings

logger = logging.getLogger("ml.evaluate")

#: A recall/precision gap above this many points between any two demographic
#: groups is flagged in the fairness section of the report.
FAIRNESS_GAP_THRESHOLD = 0.10

#: Number of points kept in the ROC / calibration curves so the JSON stays small.
CURVE_POINTS = 40


def _safe_auc(y_true: np.ndarray, scores: np.ndarray) -> float | None:
    """ROC-AUC is undefined when only one class is present."""
    if len(np.unique(y_true)) < 2:
        return None
    return float(roc_auc_score(y_true, scores))


def _safe_average_precision(y_true: np.ndarray, scores: np.ndarray) -> float | None:
    """Average precision is undefined without a positive class."""
    if len(np.unique(y_true)) < 2:
        return None
    return float(average_precision_score(y_true, scores))


def majority_baseline(y_true: np.ndarray) -> dict:
    """Always predict the most common class - the simplest possible model."""
    if len(y_true) == 0:
        return {"name": "majority_class", "accuracy": None, "note": "empty test set"}
    values, counts = np.unique(y_true, return_counts=True)
    majority = int(values[counts.argmax()])
    preds = np.full_like(y_true, majority, dtype=int)
    return {
        "name": "majority_class",
        "predicted_class": majority,
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
    }


def logistic_baseline(
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    seed: int = 42,
) -> dict:
    """A logistic-regression baseline, so the forest can be judged against a
    simple, well-understood model rather than in isolation."""
    try:
        model = Pipeline(
            [
                ("scale", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed)),
            ]
        )
        model.fit(X_train, y_train)
        scores = model.predict_proba(X_test)[:, 1]
        preds = (scores >= 0.5).astype(int)
    except Exception as exc:  # noqa: BLE001 - a baseline must never break the report
        logger.warning("logistic baseline failed: %s", exc)
        return {"name": "logistic_regression", "error": str(exc)}
    return {
        "name": "logistic_regression",
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": (lambda v: None if v is None else round(v, 4))(_safe_auc(y_test, scores)),
        "pr_auc": (lambda v: None if v is None else round(v, 4))(_safe_average_precision(y_test, scores)),
    }


def _group_metrics(y_true: np.ndarray, preds: np.ndarray, labels: np.ndarray) -> list[dict]:
    """Precision / recall per demographic group."""
    rows: list[dict] = []
    for label in sorted({str(v) for v in labels}):
        mask = np.array([str(v) == label for v in labels])
        if mask.sum() == 0:
            continue
        rows.append(
            {
                "group": label,
                "n": int(mask.sum()),
                "precision": round(float(precision_score(y_true[mask], preds[mask], zero_division=0)), 4),
                "recall": round(float(recall_score(y_true[mask], preds[mask], zero_division=0)), 4),
            }
        )
    return rows


def fairness_report(
    y_true: np.ndarray,
    preds: np.ndarray,
    df: pd.DataFrame,
    threshold: float = FAIRNESS_GAP_THRESHOLD,
) -> dict:
    """Compare precision/recall across gender and age group.

    Flags any pair of groups whose recall or precision differs by more than
    ``threshold`` points. A flagged gap is a *signal for review*, not proof of
    discrimination - it always needs a human to look at the underlying data.
    """
    report: dict = {"threshold": threshold, "groups": {}, "flags": []}

    for column in ("gender", "age_group"):
        if column not in df.columns:
            continue
        labels = df[column].fillna("Unknown").astype(str).to_numpy()
        rows = _group_metrics(y_true, preds, labels)
        report["groups"][column] = rows

        for metric in ("precision", "recall"):
            values = [(r["group"], r[metric]) for r in rows if r["n"] > 0]
            if len(values) < 2:
                continue
            best = max(values, key=lambda v: v[1])
            worst = min(values, key=lambda v: v[1])
            gap = round(best[1] - worst[1], 4)
            if gap > threshold:
                report["flags"].append(
                    {
                        "column": column,
                        "metric": metric,
                        "gap": gap,
                        "better_group": best[0],
                        "worse_group": worst[0],
                        "note": (
                            f"{metric} differs by {gap:.2f} between '{best[0]}' and "
                            f"'{worst[0]}'. Review the underlying data before acting on this."
                        ),
                    }
                )
    return report


def age_bucket(value: object) -> str:
    """Map one age to a coarse bucket used by the fairness check."""
    try:
        age = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "Unknown"
    if age < 0:
        return "Unknown"
    if age < 18:
        return "0-17"
    if age < 35:
        return "18-34"
    if age < 55:
        return "35-54"
    if age < 65:
        return "55-64"
    return "65+"


def _positive_probability(model, X) -> np.ndarray:
    """Probability of the positive class.

    A model trained on a single class only produces one probability column, so
    ``predict_proba(...)[:, 1]`` would raise an IndexError. In that case the
    model can never predict the missing class: the probability of the positive
    class is 0 when the only class is 0, and 1 when the only class is 1.
    """
    proba = np.asarray(model.predict_proba(X))
    if proba.ndim != 2 or proba.shape[1] == 1:
        classes = list(getattr(model, "classes_", [0]))
        if classes and int(classes[0]) == 1:
            return np.ones(len(proba), dtype=float)
        return np.zeros(len(proba), dtype=float)
    return proba[:, 1]


def evaluate(
    model,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    feature_names: list[str] | None = None,
    df_test: pd.DataFrame | None = None,
    X_train: pd.DataFrame | None = None,
    y_train: np.ndarray | None = None,
    baseline_X_test: pd.DataFrame | None = None,
    seed: int = 42,
) -> dict:
    """Evaluate ``model`` on the held-out test set and build the full report."""
    y_true = np.asarray(y_test, dtype=int)
    scores = _positive_probability(model, X_test)
    preds = (scores >= 0.5).astype(int)

    cm = confusion_matrix(y_true, preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    metrics = {
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
        "roc_auc": (lambda v: None if v is None else round(v, 4))(_safe_auc(y_true, scores)),
        "pr_auc": (lambda v: None if v is None else round(v, 4))(_safe_average_precision(y_true, scores)),
        "n_rows": int(len(y_true)),
        "positive_rate": round(float(y_true.mean()) if len(y_true) else 0.0, 4),
    }

    # Confusion matrix: both the 2x2 list and the four named cells, because
    # the UI wants the named cells and the chart wants the matrix.
    confusion = {
        "matrix": cm.tolist(),
        "true_negative": int(tn),
        "false_positive": int(fp),
        "false_negative": int(fn),
        "true_positive": int(tp),
    }

    # ROC curve, thinned to CURVE_POINTS points.
    roc: dict = {"points": []}
    if len(np.unique(y_true)) >= 2:
        fpr, tpr, _ = roc_curve(y_true, scores)
        step = max(1, len(fpr) // CURVE_POINTS)
        roc["points"] = [
            {"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)}
            for i in range(0, len(fpr), step)
        ]

    # Precision-recall curve, thinned to CURVE_POINTS points.
    pr: dict = {"points": []}
    if len(np.unique(y_true)) >= 2:
        precision, recall, _ = precision_recall_curve(y_true, scores)
        step = max(1, len(precision) // CURVE_POINTS)
        pr["points"] = [
            {"precision": round(float(precision[i]), 4), "recall": round(float(recall[i]), 4)}
            for i in range(0, len(precision), step)
        ]

    # Calibration (reliability) curve.
    calibration: dict = {"points": [], "bins": 10}
    if len(y_true) and len(np.unique(y_true)) >= 2:
        frac_pos, mean_pred = calibration_curve(y_true, scores, n_bins=10, strategy="uniform")
        calibration["points"] = [
            {"mean_predicted": round(float(m), 4), "fraction_positive": round(float(f), 4)}
            for m, f in zip(mean_pred, frac_pos)
        ]

    # Feature importances.
    importances: list[dict] = []
    names = feature_names or list(X_test.columns)
    raw = getattr(model, "feature_importances_", None)
    if raw is None and hasattr(model, "coef_"):
        coef = model.coef_
        raw = np.abs(coef[0] if getattr(coef, "ndim", 1) > 1 else coef)
    if raw is not None:
        order = np.argsort(raw)[::-1]
        importances = [
            {"feature": names[i], "importance": round(float(raw[i]), 6)}
            for i in order
            if i < len(names)
        ]

    # Baselines.
    baselines = {"majority_class": majority_baseline(y_true)}
    baseline_test = baseline_X_test if baseline_X_test is not None else X_test
    if X_train is not None and y_train is not None and len(X_train):
        baselines["logistic_regression"] = logistic_baseline(
            X_train, np.asarray(y_train, dtype=int), baseline_test, y_true, seed=seed
        )

    # Fairness.
    fairness: dict = {"groups": {}, "flags": [], "threshold": FAIRNESS_GAP_THRESHOLD}
    if df_test is not None and len(df_test) == len(y_true):
        fairness_df = df_test.reset_index(drop=True).copy()
        if "age" in fairness_df.columns:
            fairness_df["age_group"] = [age_bucket(a) for a in fairness_df["age"]]
        fairness = fairness_report(y_true, preds, fairness_df)

    report = {
        "metrics": metrics,
        "confusion_matrix": confusion,
        "roc_curve": roc,
        "precision_recall_curve": pr,
        "calibration_curve": calibration,
        "feature_importance": importances,
        "baselines": baselines,
        "fairness": fairness,
        "decision_support_only": True,
    }
    logger.info(
        "evaluation complete: acc=%.3f auc=%s pr_auc=%s flags=%d",
        metrics["accuracy"],
        metrics["roc_auc"],
        metrics["pr_auc"],
        len(fairness.get("flags", [])),
    )
    return report


def save_report(report: dict, out_dir: Path) -> Path:
    """Write the evaluation report as JSON into the artifact folder."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "evaluation.json"
    path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return path


def evaluate_artifact(version: str | None = None) -> dict | None:
    """Evaluate a saved artifact.

    ``version`` defaults to the ``production`` artifact. Returns ``None`` when
    no trained model is available.
    """
    base = Path(settings.ml_artifacts_dir) / (version or "production")
    model_path = base / "model.joblib"
    if not model_path.exists():
        return None

    import joblib
    from sklearn.pipeline import Pipeline

    from app.ml.cleaning import clean
    from app.ml.features import build_matrix
    from app.ml.pipeline import raw_frame
    from app.ml.synthetic import generate

    model = joblib.load(model_path)
    features = json.loads((base / "feature_names.json").read_text(encoding="utf-8"))

    df = generate(n_rows=3000, seed=settings.ml_random_seed)
    cleaned, _issues = clean(df)
    if isinstance(model, Pipeline):
        y = cleaned["no_show"].astype(int)
        X = raw_frame(cleaned)
        return evaluate(model, X, y.to_numpy(), feature_names=features, df_test=cleaned)

    X, y = build_matrix(cleaned)
    if y is None:
        return None
    for col in features:
        if col not in X.columns:
            X[col] = 0
    X = X[features]
    return evaluate(model, X, y.to_numpy(), feature_names=features, df_test=cleaned)
