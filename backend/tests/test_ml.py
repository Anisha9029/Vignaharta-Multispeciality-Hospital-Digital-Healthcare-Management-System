"""Tests for the ML pipeline: cleaning, features, evaluation and artifacts."""
import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from app.ml.cleaning import clean
from app.ml.evaluate import (
    age_bucket,
    evaluate,
    fairness_report,
    majority_baseline,
)
from app.ml.features import build_matrix
from app.ml.synthetic import generate


@pytest.fixture(scope="module")
def synthetic():
    return generate(n_rows=1200, seed=42)


def test_synthetic_generator_is_reproducible():
    a = generate(n_rows=200, seed=7)
    b = generate(n_rows=200, seed=7)
    assert len(a) == len(b) == 200
    pd.testing.assert_frame_equal(a, b)


def test_synthetic_has_real_signal():
    """The no-show label must actually depend on the features, otherwise the
    model has nothing to learn and the AUC sanity check below is meaningless."""
    df = generate(n_rows=2000, seed=42)
    lead = df["booking_lead_days"]
    corr = lead.corr(df["no_show"].astype(float))
    assert corr > 0.1, f"expected a positive lead-time signal, got {corr}"


def test_cleaning_removes_duplicates_and_imputes():
    df = generate(n_rows=300, seed=1)
    df = pd.concat([df, df.head(10)], ignore_index=True)
    cleaned, issues = clean(df)
    assert len(cleaned) == 300, "duplicate rows should be dropped"
    rules = {i["rule"] for i in issues}
    assert "deduplicate" in rules
    assert not cleaned[["age", "booking_lead_days"]].isna().any().any()


def test_build_matrix_has_expected_features():
    df = generate(n_rows=300, seed=2)
    cleaned, _ = clean(df)
    X, y = build_matrix(cleaned)
    assert y is not None and len(X) == len(y)
    for col in ("age", "booking_lead_days", "patient_history_count"):
        assert col in X.columns
    # Categorical columns are one-hot encoded, so they appear as prefixes.
    assert any(c.startswith("department_") for c in X.columns)
    buckets = [c for c in X.columns if c.startswith("lead_time_bucket_")]
    assert len(buckets) == 4, f"expected 4 lead-time buckets, got {buckets}"
    weekend = [c for c in X.columns if c.startswith("is_weekend_slot_")]
    assert len(weekend) == 2, f"expected the weekend flag to be one-hot encoded, got {weekend}"


def test_evaluation_report_structure():
    df = generate(n_rows=1500, seed=42)
    cleaned, _ = clean(df)
    X, y = build_matrix(cleaned)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    model = RandomForestClassifier(
        n_estimators=80, max_depth=6, min_samples_leaf=5,
        class_weight="balanced", random_state=42, n_jobs=-1,
    )
    model.fit(Xtr, ytr)
    report = evaluate(
        model, Xte, yte.to_numpy(), feature_names=list(X.columns),
        df_test=cleaned.iloc[Xte.index], X_train=Xtr, y_train=ytr.to_numpy(),
    )

    metrics = report["metrics"]
    for key in ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"):
        assert key in metrics
        assert 0.0 <= metrics[key] <= 1.0
    assert metrics["roc_auc"] > 0.60, f"expected a learnable signal, AUC={metrics['roc_auc']}"

    cm = report["confusion_matrix"]
    assert cm["matrix"] == [[cm["true_negative"], cm["false_positive"]],
                             [cm["false_negative"], cm["true_positive"]]]

    assert report["baselines"]["majority_class"]["name"] == "majority_class"
    assert "logistic_regression" in report["baselines"]
    assert report["feature_importance"], "expected feature importances"
    assert report["decision_support_only"] is True


def test_evaluation_handles_single_class_test_set():
    """ROC-AUC is undefined with one class; the report must not crash."""
    X = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0]})
    model = RandomForestClassifier(n_estimators=10, random_state=1).fit(
        X, np.array([0, 0, 0, 0])
    )
    report = evaluate(model, X, np.array([0, 0, 0, 0]))
    assert report["metrics"]["roc_auc"] is None
    assert report["metrics"]["pr_auc"] is None
    assert report["metrics"]["n_rows"] == 4


def test_majority_baseline_predicts_the_common_class():
    y = np.array([0, 0, 0, 1])
    base = majority_baseline(y)
    assert base["predicted_class"] == 0
    assert base["accuracy"] == 0.75


def test_fairness_flags_a_large_gap():
    """A model that performs very differently across groups must be flagged."""
    y_true = np.array([0, 1, 0, 1, 0, 1, 0, 1])
    preds = np.array([0, 0, 0, 0, 0, 1, 0, 1])
    df = pd.DataFrame({"gender": ["F", "F", "F", "F", "M", "M", "M", "M"]})
    report = fairness_report(y_true, preds, df, threshold=0.10)
    assert report["flags"], "expected a fairness flag for a large group gap"
    assert report["flags"][0]["column"] == "gender"


def test_fairness_no_flag_when_groups_are_similar():
    y_true = np.array([0, 1, 0, 1, 0, 1, 0, 1])
    preds = np.array([0, 1, 0, 1, 0, 1, 0, 1])
    df = pd.DataFrame({"gender": ["F", "F", "F", "F", "M", "M", "M", "M"]})
    report = fairness_report(y_true, preds, df, threshold=0.10)
    assert not report["flags"]


@pytest.mark.parametrize(
    "age,expected",
    [(5, "0-17"), (25, "18-34"), (45, "35-54"), (60, "55-64"), (80, "65+"), (-1, "Unknown"), ("x", "Unknown")],
)
def test_age_bucket(age, expected):
    assert age_bucket(age) == expected
