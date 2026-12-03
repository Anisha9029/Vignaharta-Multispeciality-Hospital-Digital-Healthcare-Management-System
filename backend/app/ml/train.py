"""Train/evaluate no-show RandomForest; persist artifacts + metrics.

A single fitted scikit-learn ``Pipeline`` is persisted and reused for inference.
All training rows — synthetic and verified real — pass through ``clean()`` before
the stratified split. Promotion of the new model is guarded: the previous known
good production directory is copied first and restored if validation fails.
"""
from __future__ import annotations

import json
import logging
import shutil
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from app.core.config import settings
from app.ml.cleaning import clean
from app.ml.evaluate import evaluate
from app.ml.pipeline import build_pipeline, fit_feature_columns, raw_frame
from app.ml.plots import build_model_card, build_plots

logger = logging.getLogger("ml.train")

ARTIFACT_FILES = (
    "model.joblib",
    "metrics.json",
    "feature_names.json",
    "evaluation.json",
    "model_card.md",
    "cleaning_issues.json",
)


def _artifacts_dir(version: str) -> Path:
    d = Path(settings.ml_artifacts_dir) / version
    d.mkdir(parents=True, exist_ok=True)
    return d


def _validate_artifacts(path: Path) -> None:
    missing = [name for name in ARTIFACT_FILES if not (path / name).is_file()]
    if missing:
        raise RuntimeError(f"incomplete model artifacts: {', '.join(missing)}")
    joblib.load(path / "model.joblib")
    for name in ("metrics.json", "feature_names.json", "evaluation.json", "cleaning_issues.json"):
        json.loads((path / name).read_text(encoding="utf-8"))


def _copy_artifacts(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in ARTIFACT_FILES:
        source_file = source / name
        if source_file.exists():
            shutil.copy2(source_file, target / name)
    source_plots = source / "plots"
    if source_plots.exists():
        target_plots = target / "plots"
        if target_plots.exists():
            shutil.rmtree(target_plots)
        shutil.copytree(source_plots, target_plots)


def promote(source: Path) -> Path:
    """Atomically-ish swap production artifacts, preserving the last good copy."""
    root = Path(settings.ml_artifacts_dir)
    production = root / "production"
    previous = root / "production.previous"
    if previous.exists():
        shutil.rmtree(previous)
    if production.exists():
        shutil.copytree(production, previous)
    try:
        _copy_artifacts(source, production)
        _validate_artifacts(production)
    except Exception:
        if production.exists():
            shutil.rmtree(production)
        if previous.exists():
            shutil.copytree(previous, production)
        raise
    return production


def restore_previous_production() -> bool:
    """Restore the last known-good artifacts if a later step fails."""
    root = Path(settings.ml_artifacts_dir)
    production = root / "production"
    previous = root / "production.previous"
    if not previous.exists():
        return False
    if production.exists():
        shutil.rmtree(production)
    shutil.copytree(previous, production)
    return True


def train(df: pd.DataFrame, seed: int = 42, test_size: float = 0.2) -> dict:
    """Build, evaluate and promote a model. Returns the version and metrics."""
    cleaned, issues = clean(df)
    if "no_show" not in cleaned.columns:
        raise ValueError("training data must include the no_show target")
    if len(cleaned) < 20:
        raise ValueError("at least 20 cleaned rows are required to train a model")

    y = cleaned["no_show"].astype(int).reset_index(drop=True)
    raw = raw_frame(cleaned).reset_index(drop=True)
    indices = np.arange(len(raw))
    stratify = y if y.value_counts().min() >= 2 else None
    train_idx, test_idx = train_test_split(
        indices, test_size=test_size, random_state=seed, stratify=stratify
    )

    pipeline = build_pipeline(seed=seed)
    X_train = raw.iloc[train_idx]
    X_test = raw.iloc[test_idx]
    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]
    pipeline.fit(X_train, y_train)

    feature_names = fit_feature_columns(pipeline)
    feature_step = pipeline.named_steps["features"]
    prep_step = pipeline.named_steps["prep"]
    baseline_X_train = prep_step.transform(feature_step.transform(X_train))
    baseline_X_test = prep_step.transform(feature_step.transform(X_test))

    report = evaluate(
        pipeline,
        X_test,
        y_test.to_numpy(),
        feature_names=feature_names,
        df_test=cleaned.iloc[test_idx].reset_index(drop=True),
        X_train=baseline_X_train,
        y_train=y_train.to_numpy(),
        baseline_X_test=baseline_X_test,
        seed=seed,
    )
    metrics = dict(report["metrics"])
    metrics.update(
        {
            "confusion_matrix": report["confusion_matrix"]["matrix"],
            "n_rows": int(len(cleaned)),
            "n_train_rows": int(len(train_idx)),
            "trained_at": datetime.utcnow().isoformat() + "Z",
        }
    )

    version = datetime.utcnow().strftime("noshow-%Y%m%d-%H%M%S")
    out = _artifacts_dir(version)
    joblib.dump(pipeline, out / "model.joblib")
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    (out / "feature_names.json").write_text(json.dumps(feature_names, indent=2), encoding="utf-8")
    (out / "evaluation.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    (out / "cleaning_issues.json").write_text(json.dumps(issues, indent=2, default=str), encoding="utf-8")

    images = build_plots(report, out / "plots")
    labelled_rows = int((cleaned["is_synthetic"] == 0).sum()) if "is_synthetic" in cleaned.columns else 0
    synthetic_rows = int((cleaned["is_synthetic"] == 1).sum()) if "is_synthetic" in cleaned.columns else len(cleaned)
    card = build_model_card(
        version=version,
        metrics=metrics,
        report=report,
        labelled_rows=labelled_rows,
        synthetic_rows=synthetic_rows,
        images=images,
    )
    (out / "model_card.md").write_text(card, encoding="utf-8")
    _validate_artifacts(out)
    promote(out)

    # A retrained artifact invalidates the in-process prediction cache.
    from app.ml.predict import clear_model_cache

    clear_model_cache()
    logger.info("trained %s accuracy=%.3f auc=%s", version, metrics["accuracy"], metrics["roc_auc"])
    return {
        "version": version,
        "metrics": metrics,
        "artifact_dir": str(out),
        "labelled_rows": labelled_rows,
        "synthetic_rows": synthetic_rows,
        "cleaning_issues": issues,
    }
