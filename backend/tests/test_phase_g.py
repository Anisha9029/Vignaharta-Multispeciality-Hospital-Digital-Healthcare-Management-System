"""Phase G tests: synthetic Excel dataset and reproducible EDA artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from app.ml.dataset import (
    DEFAULT_DATASET_PATH,
    DEFAULT_ROWS,
    PII_COLUMNS,
    read_dataset,
    write_workbook,
)
from scripts.eda import analyze


def test_shipped_workbook_is_synthetic_and_de_identified():
    assert DEFAULT_DATASET_PATH.is_file(), "run `python -m scripts.eda` to generate the workbook"
    df = read_dataset(DEFAULT_DATASET_PATH)
    assert len(df) == DEFAULT_ROWS
    assert df["is_synthetic"].eq(1).all()
    assert not PII_COLUMNS.intersection(df.columns)
    assert "patient_key" in df.columns
    assert df["patient_key"].str.startswith("SYN-PAT-").all()
    assert "no_show" in df.columns and set(df["no_show"].unique()) == {0, 1}
    rate = float(df["no_show"].mean())
    assert 0.15 <= rate <= 0.25, f"synthetic no-show rate {rate:.3f} outside 15-25%"


def test_workbook_generation_is_reproducible(tmp_path: Path):
    first_path, first = write_workbook(tmp_path / "first.xlsx", n_rows=180, seed=17)
    second_path, second = write_workbook(tmp_path / "second.xlsx", n_rows=180, seed=17)
    assert first_path.is_file() and second_path.is_file()
    pd.testing.assert_frame_equal(first, second)
    assert read_dataset(first_path).shape == (180, 20)


def test_eda_report_and_summary_are_generated_from_workbook(tmp_path: Path):
    dataset, _ = write_workbook(tmp_path / "dataset.xlsx", n_rows=240, seed=23)
    summary_path = tmp_path / "summary.json"
    report_path = tmp_path / "EDA_REPORT.md"
    plot_dir = tmp_path / "plots"

    summary = analyze(
        dataset,
        summary_path=summary_path,
        report_path=report_path,
        plot_dir=plot_dir,
    )

    assert summary["synthetic_only"] is True
    assert summary["shape"] == {"rows": 240, "columns": 20}
    assert summary["data_quality"]["pii_columns_found"] == []
    assert summary["data_quality"]["synthetic_rows"] == 240
    assert "1" in summary["class_balance"] and "0" in summary["class_balance"]
    assert len(summary["plots"]) == 5
    assert len(summary["data_dictionary"]) == 20

    saved = json.loads(summary_path.read_text(encoding="utf-8"))
    assert saved["shape"] == summary["shape"]
    report = report_path.read_text(encoding="utf-8")
    assert "Synthetic data notice" in report
    assert "Data dictionary" in report
    assert "Correlation matrix" in report
    for plot in summary["plots"]:
        assert (plot_dir / plot).is_file(), f"missing plot {plot}"
        assert f"eda/{plot}" in report
