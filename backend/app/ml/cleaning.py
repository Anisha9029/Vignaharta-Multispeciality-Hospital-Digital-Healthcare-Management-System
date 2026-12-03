"""Cleaning rules: types, missing, outliers, de-duplication. Logs issues."""
import logging

import numpy as np
import pandas as pd

logger = logging.getLogger("ml.cleaning")

MEDIAN_FILL = ["age", "booking_lead_days"]
CATEGORICAL_FILL = ["department"]


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    issues: list[dict] = []
    out = df.copy()

    before = len(out)
    out.drop_duplicates(subset=["appointment_id"], keep="first", inplace=True)
    removed = before - len(out)
    if removed:
        issues.append({"rule": "deduplicate", "detail": f"{removed} duplicate appointment_id rows"})

    out["booked_at"] = pd.to_datetime(out["booked_at"], errors="coerce")
    out["slot_start"] = pd.to_datetime(out["slot_start"], errors="coerce")
    bad_dates = int(out["slot_start"].isna().sum())
    if bad_dates:
        out.dropna(subset=["slot_start"], inplace=True)
        issues.append({"rule": "datetime_parse", "detail": f"{bad_dates} unparseable slot_start dropped"})

    # Outliers
    n_age = int(((out["age"] < 0) | (out["age"] > 110)).sum())
    out.loc[(out["age"] < 0) | (out["age"] > 110), "age"] = np.nan
    if n_age:
        issues.append({"rule": "age_outlier", "detail": f"{n_age} ages outside 0-110 set to NaN"})
    n_lead = int((out["booking_lead_days"] < 0).sum())
    out.loc[out["booking_lead_days"] < 0, "booking_lead_days"] = np.nan
    if n_lead:
        issues.append({"rule": "lead_negative", "detail": f"{n_lead} negative booking lead days set to NaN"})

    # Missing fill
    for col in MEDIAN_FILL:
        n_missing = int(out[col].isna().sum())
        if n_missing:
            out[col] = out[col].fillna(out[col].median())
            issues.append({"rule": f"fill_median_{col}", "detail": f"{n_missing} values"})
    for col in CATEGORICAL_FILL:
        n_missing = int(out[col].isna().sum())
        if n_missing:
            out[col] = out[col].fillna("Unknown")
            issues.append({"rule": f"fill_category_{col}", "detail": f"{n_missing} values"})

    if "no_show" in out.columns:
        out["no_show"] = out["no_show"].astype(int)
        bad_target = out["no_show"].isin([0, 1]).eq(False).sum()
        if bad_target:
            out = out[out["no_show"].isin([0, 1])]
            issues.append({"rule": "target_binary", "detail": f"{bad_target} rows dropped"})

    out.reset_index(drop=True, inplace=True)
    logger.info("cleaning complete: %s rows, %s issues", len(out), len(issues))
    return out, issues
