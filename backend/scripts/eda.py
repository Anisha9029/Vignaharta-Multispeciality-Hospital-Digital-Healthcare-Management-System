"""Generate the synthetic Excel dataset and a reproducible EDA report.

Usage (from ``backend/``)::

    python -m scripts.eda

Outputs:

* ``app/ml/data/hospital_dataset.xlsx`` — labelled synthetic dataset
* ``app/ml/data/eda_summary.json`` — machine-readable EDA results
* ``docs/eda/*.png`` — five dependency-free charts
* ``docs/EDA_REPORT.md`` — human-readable report with embedded charts

No real patient record is read or exported. Every row is marked synthetic.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless Windows/CI safe

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from app.ml.cleaning import clean  # noqa: E402
from app.ml.dataset import (  # noqa: E402
    DATA_DICTIONARY,
    DEFAULT_DATASET_PATH,
    DEFAULT_ROWS,
    DEFAULT_SEED,
    PII_COLUMNS,
    read_dataset,
    write_workbook,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_SUMMARY_PATH = BACKEND_DIR / "app" / "ml" / "data" / "eda_summary.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "docs" / "EDA_REPORT.md"
DEFAULT_PLOT_DIR = REPO_ROOT / "docs" / "eda"


def _value(value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "—"
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.4f}"
    return str(value)


def _md_table(columns: list[str], rows: list[list]) -> str:
    header = "| " + " | ".join(columns) + " |"
    divider = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(_value(v) for v in row) + " |" for row in rows]
    return "\n".join([header, divider, *body])


def _plots(df: pd.DataFrame, cleaned: pd.DataFrame, plot_dir: Path) -> list[str]:
    plot_dir.mkdir(parents=True, exist_ok=True)
    names: list[str] = []

    fig, ax = plt.subplots(figsize=(6.4, 4))
    counts = df["no_show"].value_counts().sort_index()
    ax.bar(["Attended (0)", "No-show (1)"], [int(counts.get(0, 0)), int(counts.get(1, 0))],
           color=["#0f766e", "#f97316"])
    ax.set_title("Class balance (synthetic rows)")
    ax.set_ylabel("Appointments")
    fig.tight_layout()
    fig.savefig(plot_dir / "class_balance.png", dpi=130)
    plt.close(fig)
    names.append("class_balance.png")

    fig, ax = plt.subplots(figsize=(7.2, 4))
    rates = df.groupby("department")["no_show"].mean().sort_values()
    ax.barh(rates.index, rates.values, color="#0f766e")
    ax.set_title("No-show rate by department")
    ax.set_xlabel("Rate")
    fig.tight_layout()
    fig.savefig(plot_dir / "no_show_by_department.png", dpi=130)
    plt.close(fig)
    names.append("no_show_by_department.png")

    fig, ax = plt.subplots(figsize=(6.4, 4))
    ages = df["age"].dropna()
    ages = ages[(ages >= 0) & (ages <= 110)]
    ax.hist(ages, bins=30, color="#14b8a6", edgecolor="white")
    ax.set_title("Age distribution (valid values)")
    ax.set_xlabel("Age (years)")
    fig.tight_layout()
    fig.savefig(plot_dir / "age_distribution.png", dpi=130)
    plt.close(fig)
    names.append("age_distribution.png")

    fig, ax = plt.subplots(figsize=(7.2, 4))
    buckets = pd.cut(
        cleaned["booking_lead_days"], bins=[-1, 2, 7, 21, 100000],
        labels=["0-2d", "3-7d", "8-21d", "21d+"],
    ).astype(str)
    lead_rates = cleaned.assign(bucket=buckets).groupby("bucket")["no_show"].mean()
    ax.bar(lead_rates.index, lead_rates.values, color=["#0f766e", "#14b8a6", "#f59e0b", "#f97316"])
    ax.set_title("No-show rate by booking lead time (cleaned)")
    ax.set_ylabel("Rate")
    fig.tight_layout()
    fig.savefig(plot_dir / "lead_time_no_show.png", dpi=130)
    plt.close(fig)
    names.append("lead_time_no_show.png")

    numeric = df.select_dtypes(include="number")
    correlation = numeric.corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(7.4, 6))
    image = ax.imshow(correlation, cmap="RdYlGn", vmin=-1, vmax=1)
    ax.set_xticks(range(len(correlation.columns)), correlation.columns, rotation=90, fontsize=7)
    ax.set_yticks(range(len(correlation.index)), correlation.index, fontsize=7)
    ax.set_title("Numeric feature correlation")
    fig.colorbar(image, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(plot_dir / "correlation_heatmap.png", dpi=130)
    plt.close(fig)
    names.append("correlation_heatmap.png")
    return names


def analyze(
    dataset_path: str | Path = DEFAULT_DATASET_PATH,
    *,
    summary_path: str | Path = DEFAULT_SUMMARY_PATH,
    report_path: str | Path = DEFAULT_REPORT_PATH,
    plot_dir: str | Path = DEFAULT_PLOT_DIR,
) -> dict:
    """Run EDA on the workbook and write the JSON summary + Markdown report."""
    df = read_dataset(dataset_path)
    if "no_show" not in df.columns:
        raise ValueError("dataset must contain the no_show target")

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    describe = df[numeric_cols].describe().T
    missing = df.isna().sum()
    duplicates = {
        "full_rows": int(df.duplicated().sum()),
        "appointment_id": int(df.duplicated(subset=["appointment_id"]).sum()),
        "patient_key_slot": int(
            df.duplicated(subset=["patient_key", "slot_start", "doctor_id"]).sum()
        ),
    }
    class_counts = df["no_show"].value_counts().sort_index()
    class_balance = {
        str(int(k)): {"count": int(v), "percent": round(100 * v / len(df), 2)}
        for k, v in class_counts.items()
    }
    booked = pd.to_datetime(df["booked_at"], errors="coerce")
    slot = pd.to_datetime(df["slot_start"], errors="coerce")
    quality = {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "pii_columns_found": sorted(PII_COLUMNS.intersection(df.columns)),
        "synthetic_rows": int(df.get("is_synthetic", pd.Series(dtype=int)).sum()),
        "age_missing": int(df["age"].isna().sum()),
        "age_out_of_range": int(((df["age"] < 0) | (df["age"] > 110)).sum()),
        "negative_booking_lead": int((df["booking_lead_days"] < 0).sum()),
        "unparseable_booked_at": int(booked.isna().sum()),
        "unparseable_slot_start": int(slot.isna().sum()),
        "slot_before_booking": int((slot < booked).sum()),
        "invalid_target": int((~df["no_show"].isin([0, 1])).sum()),
    }
    cleaned, cleaning_issues = clean(df)
    correlation = df[numeric_cols].corr(numeric_only=True)
    images = _plots(df, cleaned, Path(plot_dir))

    summary = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "dataset": str(dataset_path),
        "synthetic_only": True,
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(value) for col, value in missing.items()},
        "duplicates": duplicates,
        "class_balance": class_balance,
        "descriptive_statistics": json.loads(describe.to_json(orient="index")),
        "correlations": json.loads(correlation.to_json()),
        "data_quality": quality,
        "cleaning_issues": cleaning_issues,
        "rows_after_cleaning": int(len(cleaned)),
        "plots": images,
        "data_dictionary": DATA_DICTIONARY,
    }
    summary_path = Path(summary_path)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    quality_rows = [[key, _value(value)] for key, value in quality.items()]
    missing_rows = [[col, int(value)] for col, value in missing.items()]
    stats_rows = []
    for index, row in describe.iterrows():
        stats_rows.append(
            [index] + [_value(row[key]) for key in ("count", "mean", "std", "min", "50%", "max")]
        )
    corr_cols = list(correlation.columns)
    corr_rows = [
        [index, *[correlation.loc[index, col] for col in corr_cols]]
        for index in correlation.index
    ]
    plot_links = "\n".join(
        f"![{Path(name).stem.replace('_', ' ')}](eda/{name})" for name in images
    )
    dictionary_rows = [
        [item["column"], item["type"], item["unit"], item["description"]]
        for item in DATA_DICTIONARY
    ]
    cleaning_rows = [[item["rule"], item["detail"]] for item in cleaning_issues]
    class_rows = [[label, values["count"], values["percent"]] for label, values in class_balance.items()]

    report = f"""# Exploratory Data Analysis — synthetic no-show dataset

> **Synthetic data notice:** every row in this workbook is generated from a seeded script and marked `is_synthetic=1`.
> It contains pseudonymous keys only and is **not** hospital patient data. It must not be used to report clinical or operational outcomes.

- Generated: {summary['generated_at']}
- Source workbook: `{dataset_path}`
- Machine-readable results: `{summary_path}`
- Rows × columns: **{summary['shape']['rows']} × {summary['shape']['columns']}**
- Rows after documented cleaning: **{summary['rows_after_cleaning']}**

## 1. Data dictionary

{_md_table(["Column", "Type", "Unit", "Description"], dictionary_rows)}

## 2. Data quality and cleaning flags

{_md_table(["Check", "Value"], quality_rows)}

Documented cleaning actions (`app.ml.cleaning.clean`):

{_md_table(["Rule", "Detail"], cleaning_rows or [["none", "No cleaning rules fired"]])}

PII columns found: **{', '.join(quality['pii_columns_found']) or 'none'}**.
Rows with a synthetic marker: **{quality['synthetic_rows']} / {quality['rows']}**.

## 3. Missing values

{_md_table(["Column", "Missing"], missing_rows)}

## 4. Descriptive statistics (numeric columns)

{_md_table(["Column", "Count", "Mean", "Std", "Min", "Median", "Max"], stats_rows)}

## 5. Label balance

{_md_table(["no_show", "Count", "Percent"], class_rows)}

## 6. Duplicates

{_md_table(["Check", "Count"], [[key, value] for key, value in duplicates.items()])}

## 7. Correlation matrix (numeric columns)

{_md_table(["", *corr_cols], corr_rows)}

## 8. Visualizations

{plot_links}

## 9. Interpretation and limits

- The dataset was built with an explicit latent risk signal (booking lead time, prior no-shows, reminders, distance, conflicts), so a model can learn from it; this is **synthetic signal**, not evidence about real patients.
- Injected dirt (missing ages, negative lead days and impossible ages) is intentional so the cleaning pipeline has measurable work.
- Fairness columns are synthetic demographic categories; any gap is a pipeline test, not a finding about hospital care.
- Do not use these metrics for staffing, clinical triage or patient communication. `docs/ML_PIPELINE.md` records the model card and limitations.
"""
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(f"dataset: {dataset_path}")
    print(f"summary: {summary_path}")
    print(f"report:  {report_path}")
    print(f"rows: {summary['shape']['rows']} · synthetic: {quality['synthetic_rows']} · plots: {len(images)}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_PATH))
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY_PATH))
    parser.add_argument("--report", default=str(DEFAULT_REPORT_PATH))
    parser.add_argument("--plots", default=str(DEFAULT_PLOT_DIR))
    parser.add_argument("--rows", type=int, default=DEFAULT_ROWS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--no-regenerate", action="store_true",
                        help="analyze the existing workbook without rewriting it")
    args = parser.parse_args()
    if not args.no_regenerate:
        write_workbook(args.dataset, n_rows=args.rows, seed=args.seed)
    analyze(args.dataset, summary_path=args.summary, report_path=args.report, plot_dir=args.plots)


if __name__ == "__main__":
    main()
