"""Configurable vital-sign thresholds and abnormal detection.

The ranges below are conservative adult reference ranges. They are **not** a
diagnosis: an abnormal flag only asks a clinician to review the reading. Admins
can override any range by saving a JSON object under ``vital_thresholds`` in the
``system_settings`` table; unset keys fall back to these defaults.

See ``docs/VITAL_MONITORING.md`` for the documented ranges and the override API.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

SETTING_KEY = "vital_thresholds"

# Each entry: inclusive min/max. ``None`` means "no bound on that side".
DEFAULT_THRESHOLDS: dict[str, dict[str, Any]] = {
    "temperature_c": {"min": 35.0, "max": 38.0, "label": "temperature outside 35-38 C"},
    "bp_systolic": {"min": 90, "max": 140, "label": "systolic BP outside 90-140 mmHg"},
    "bp_diastolic": {"min": 60, "max": 90, "label": "diastolic BP outside 60-90 mmHg"},
    "heart_rate": {"min": 50, "max": 120, "label": "heart rate outside 50-120 bpm"},
    "spo2": {"min": 94, "max": None, "label": "SpO2 below 94%"},
    "respiratory_rate": {"min": 12, "max": 20, "label": "respiratory rate outside 12-20 /min"},
    "blood_sugar": {"min": 70, "max": 200, "label": "blood sugar outside 70-200 mg/dL"},
    "pain_level": {"min": None, "max": 6, "label": "pain level 7 or higher"},
}


def _merge_defaults(raw: Any) -> dict[str, dict[str, Any]]:
    merged = {key: dict(value) for key, value in DEFAULT_THRESHOLDS.items()}
    if not isinstance(raw, dict):
        return merged
    for key, value in raw.items():
        if key not in merged or not isinstance(value, dict):
            continue
        entry = merged[key]
        if "min" in value:
            entry["min"] = value["min"]
        if "max" in value:
            entry["max"] = value["max"]
        if value.get("label"):
            entry["label"] = str(value["label"])[:120]
    return merged


def load_thresholds(db: Session) -> dict[str, dict[str, Any]]:
    """Return the effective thresholds (defaults merged with any admin override)."""
    from app.db.models.system import SystemSetting

    row = db.execute(
        select(SystemSetting).where(SystemSetting.key == SETTING_KEY)
    ).scalar_one_or_none()
    if row is None or not row.value:
        return _merge_defaults(None)
    try:
        return _merge_defaults(json.loads(row.value))
    except (TypeError, ValueError):
        return _merge_defaults(None)


def evaluate_values(
    values: Mapping[str, Any],
    thresholds: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[str]:
    """Return human-readable reasons for any out-of-range readings.

    Actual values are never altered; this only produces descriptive flags.
    """
    ranges = thresholds or DEFAULT_THRESHOLDS
    reasons: list[str] = []
    for key, spec in ranges.items():
        value = values.get(key)
        if value is None:
            continue
        low = spec.get("min")
        high = spec.get("max")
        if low is not None and value < low:
            reasons.append(spec.get("label") or f"{key} below {low}")
        elif high is not None and value > high:
            reasons.append(spec.get("label") or f"{key} above {high}")
    return reasons
