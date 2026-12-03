"""Feature matrix + explained top-5 factors."""
import pandas as pd

NUMERIC = [
    "booking_lead_days",
    "patient_history_count",
    "age",
    "previous_no_shows",
    "reminder_sent",
    "same_hour_conflict",
]
CATEGORICAL = ["department", "gender", "distance_band", "appointment_type"]
DERIVED = ["lead_time_bucket", "is_weekend_slot", "hour_bucket", "day_of_week"]


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived features with safe defaults for real appointment scoring."""
    out = df.copy()
    out["lead_time_bucket"] = pd.cut(
        out["booking_lead_days"], bins=[-1, 2, 7, 21, 100000], labels=["0-2d", "3-7d", "8-21d", "21d+"]
    ).astype(str)
    if "slot_start" in out.columns:
        slot = pd.to_datetime(out["slot_start"], errors="coerce")
        out["is_weekend_slot"] = (slot.dt.weekday >= 5).fillna(False).astype(int)
        out["month"] = slot.dt.month.fillna(0).astype(int)
        out["hour_bucket"] = slot.dt.hour.map(
            lambda h: "MORNING" if h < 12 else "AFTERNOON" if h < 16 else "EVENING"
        ).fillna("Unknown")
        out["day_of_week"] = slot.dt.day_name().fillna("Unknown")
    else:
        out["is_weekend_slot"] = 0
        out["month"] = 0
        out["hour_bucket"] = "Unknown"
        out["day_of_week"] = "Unknown"

    # Real appointment rows may not carry every synthetic demographic field.
    # Explicit defaults keep training and serving columns aligned and visible.
    for column in ("previous_no_shows", "reminder_sent", "same_hour_conflict"):
        if column not in out.columns:
            out[column] = 0
    for column, default in (
        ("gender", "Unknown"),
        ("distance_band", "Unknown"),
        ("appointment_type", "NEW"),
    ):
        if column not in out.columns:
            out[column] = default
    return out


def build_matrix(df: pd.DataFrame):
    """Returns (X, y) with one-hot encoding aligned for inference reuse."""
    feat = add_features(df)
    columns = NUMERIC + CATEGORICAL + DERIVED + (["month"] if "month" in feat.columns else [])
    X = pd.get_dummies(feat[columns], columns=CATEGORICAL + DERIVED, dtype=int)
    y = feat["no_show"].astype(int) if "no_show" in feat.columns else None
    return X, y


def top_factors(model, feature_names: list[str], row, k: int = 5) -> list[dict]:
    """Coefficient or impurity-based contribution of the top-k features."""
    import numpy as np

    if hasattr(model, "feature_importances_"):
        scores = model.feature_importances_
    elif hasattr(model, "coef_"):
        scores = np.abs(model.coef_[0] if getattr(model.coef_, "ndim", 1) > 1 else model.coef_)
    else:
        return []
    order = np.argsort(scores)[::-1][:k]
    return [{"feature": feature_names[i], "score": round(float(scores[i]), 4)} for i in order]
