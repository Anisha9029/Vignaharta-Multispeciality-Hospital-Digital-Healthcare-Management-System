"""Evaluation plots and a human-readable model card.

Every chart is derived from the stored evaluation report; no live patient data
or secret is rendered. The model card makes the synthetic provenance and the
decision-support-only limitation impossible to miss.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402


def build_plots(report: dict, out_dir: Path) -> list[str]:
    """Write PNG charts from an evaluation report and return their filenames."""
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []

    # Confusion matrix.
    cm = report.get("confusion_matrix", {})
    matrix = cm.get("matrix") or [
        [cm.get("true_negative", 0), cm.get("false_positive", 0)],
        [cm.get("false_negative", 0), cm.get("true_positive", 0)],
    ]
    fig, ax = plt.subplots(figsize=(4.8, 4))
    image = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks([0, 1], ["Predicted 0", "Predicted 1"])
    ax.set_yticks([0, 1], ["Actual 0", "Actual 1"])
    for row in range(2):
        for col in range(2):
            ax.text(col, row, str(matrix[row][col]), ha="center", va="center", fontsize=12)
    ax.set_title("Confusion matrix")
    fig.colorbar(image, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(out_dir / "confusion_matrix.png", dpi=130)
    plt.close(fig)
    created.append("confusion_matrix.png")

    roc = report.get("roc_curve", {}).get("points", [])
    if roc:
        fig, ax = plt.subplots(figsize=(5, 4.6))
        ax.plot([p["fpr"] for p in roc], [p["tpr"] for p in roc], color="#0f766e", lw=2)
        ax.plot([0, 1], [0, 1], "--", color="#94a3b8", lw=1, label="chance")
        ax.set_xlabel("False positive rate")
        ax.set_ylabel("True positive rate")
        ax.set_title("ROC curve")
        ax.legend(loc="lower right")
        fig.tight_layout()
        fig.savefig(out_dir / "roc_curve.png", dpi=130)
        plt.close(fig)
        created.append("roc_curve.png")

    pr = report.get("precision_recall_curve", {}).get("points", [])
    if pr:
        fig, ax = plt.subplots(figsize=(5, 4.6))
        ax.plot([p["recall"] for p in pr], [p["precision"] for p in pr], color="#f97316", lw=2)
        baseline = report.get("metrics", {}).get("positive_rate", 0)
        ax.axhline(baseline, color="#94a3b8", ls="--", lw=1, label="prevalence baseline")
        ax.set_xlabel("Recall")
        ax.set_ylabel("Precision")
        ax.set_title("Precision–recall curve")
        ax.legend(loc="upper right")
        fig.tight_layout()
        fig.savefig(out_dir / "precision_recall_curve.png", dpi=130)
        plt.close(fig)
        created.append("precision_recall_curve.png")

    calibration = report.get("calibration_curve", {}).get("points", [])
    if calibration:
        fig, ax = plt.subplots(figsize=(5, 4.6))
        ax.plot(
            [p["mean_predicted"] for p in calibration],
            [p["fraction_positive"] for p in calibration],
            marker="o", color="#0f766e", lw=2,
        )
        ax.plot([0, 1], [0, 1], "--", color="#94a3b8", lw=1, label="perfect calibration")
        ax.set_xlabel("Mean predicted probability")
        ax.set_ylabel("Observed positive fraction")
        ax.set_title("Calibration")
        ax.legend(loc="lower right")
        fig.tight_layout()
        fig.savefig(out_dir / "calibration.png", dpi=130)
        plt.close(fig)
        created.append("calibration.png")

    importance = report.get("feature_importance", [])[:12]
    if importance:
        fig, ax = plt.subplots(figsize=(7, 4.6))
        names = [item["feature"] for item in importance][::-1]
        values = [item["importance"] for item in importance][::-1]
        ax.barh(names, values, color="#14b8a6")
        ax.set_title("Top feature importances")
        ax.set_xlabel("Impurity-based importance")
        fig.tight_layout()
        fig.savefig(out_dir / "feature_importance.png", dpi=130)
        plt.close(fig)
        created.append("feature_importance.png")

    return created


def _fmt(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def build_model_card(
    *,
    version: str,
    metrics: dict,
    report: dict,
    labelled_rows: int,
    synthetic_rows: int,
    images: list[str],
) -> str:
    """Return a Markdown model card with provenance, metrics and limitations."""
    metric_rows = "\n".join(
        f"| {key} | {_fmt(value)} |" for key, value in metrics.items() if isinstance(value, (int, float, str))
    )
    baseline_rows = "\n".join(
        f"| {name} | {_fmt(row.get('accuracy'))} | {_fmt(row.get('precision'))} | {_fmt(row.get('recall'))} | {_fmt(row.get('f1'))} |"
        for name, row in report.get("baselines", {}).items()
    )
    flags = report.get("fairness", {}).get("flags", [])
    flag_rows = "\n".join(
        f"| {flag.get('column')} | {flag.get('metric')} | {_fmt(flag.get('gap'))} | {flag.get('worse_group')} vs {flag.get('better_group')} |"
        for flag in flags
    ) or "| — | — | — | No flags raised |"
    image_rows = "\n".join(f"![{Path(name).stem.replace('_', ' ')}](plots/{name})" for name in images)
    return f"""# Model card — {version}

> **Decision support only.** This model must never auto-cancel, reject or prioritise an appointment, and it is not a clinical device.

## Intended use
- Advisory no-show likelihood for hospital staff reviewing appointments.
- Global feature importances are model diagnostics, not case-specific causes.

## Data provenance
- Synthetic rows: **{synthetic_rows}** from the seeded `app/ml/synthetic.py` generator.
- Verified labelled real rows included: **{labelled_rows}** (pseudonymous, derived features only; no names, phone numbers or addresses).
- All rows pass `app.ml.cleaning.clean()` before the stratified train/test split.

## Preprocessing and algorithm
- One fitted scikit-learn `Pipeline`: derived features → median/constant imputation → one-hot encoding → RandomForestClassifier.
- The same fitted pipeline is persisted and reused at inference, eliminating train/serve skew.
- Random seed is fixed; preprocessing never sees the held-out labels.

## Holdout metrics

| Metric | Value |
| --- | --- |
{metric_rows}

## Baselines

| Model | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
{baseline_rows}

## Fairness review

| Column | Metric | Gap | Worse vs better group |
| --- | --- | --- | --- |
{flag_rows}

Gaps are review signals only; a human must inspect the underlying data before acting.

## Evaluation charts

{image_rows}

## Limitations and safeguards
- Synthetic signal is not evidence about real patients; treat all scores as provisional until verified outcomes accumulate.
- `MIN_NEW_RECORDS = 20` verified new labels are required for automatic retraining; admin force-retraining is audited.
- The last known-good production artifacts are backed up before promotion and restored if promotion fails.
- No prediction is written back to appointment status. See `docs/ML_PIPELINE.md` for the operating procedure.

## Machine-readable report
Complete curves, confusion matrix and importances are stored in `evaluation.json`.
"""


def save_model_card(card: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "model_card.md"
    path.write_text(card, encoding="utf-8")
    return path


def load_report(out_dir: Path) -> dict:
    return json.loads((out_dir / "evaluation.json").read_text(encoding="utf-8"))
