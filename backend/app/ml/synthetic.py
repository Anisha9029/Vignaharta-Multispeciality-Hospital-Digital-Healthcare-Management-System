"""Synthetic appointment history generator (no real PHI, seeded, logged).

The workbook used for EDA and the training dataframe both come from this single
generator. Every row is explicitly marked ``is_synthetic=1`` and keys are
pseudonymous; no name, mobile number or address is ever produced here.
"""
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

DEPARTMENTS = [
    "Cardiology",
    "Orthopedics",
    "Pediatrics",
    "Dermatology",
    "General Medicine",
    "ENT",
]

WEEKDAY_SLOT_HOURS = [9, 10, 11, 14, 15, 16, 17]

#: Fixed epoch used as the origin of the synthetic timeline. Using the current
#: clock would make repeated seeded runs differ and break reproducibility.
SYNTHETIC_EPOCH = datetime(2024, 1, 1, 0, 0, 0)

#: Columns shipped in the Excel dataset. Order is stable so regenerating the
#: workbook produces an identical dataframe.
DATASET_COLUMNS = [
    "appointment_id",
    "patient_key",
    "booked_at",
    "slot_start",
    "department",
    "doctor_id",
    "booking_lead_days",
    "patient_history_count",
    "previous_no_shows",
    "age",
    "gender",
    "distance_band",
    "appointment_type",
    "reminder_sent",
    "same_hour_conflict",
    "day_of_week",
    "hour_bucket",
    "month",
    "is_synthetic",
    "no_show",
]


def generate(n_rows: int = 20000, seed: int = 42) -> pd.DataFrame:
    """Generate a reproducible, labelled, de-identified appointment dataset."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    rows = []
    base = SYNTHETIC_EPOCH
    for index in range(n_rows):
        booked_at = base + timedelta(days=rng.randint(0, 730))
        day_offset = int(np_rng.exponential(12))  # booking lead time
        appt_day = booked_at + timedelta(days=day_offset)
        dept = rng.choice(DEPARTMENTS)
        doctor_id = f"SYN-DOC-{rng.randint(1, 12):03d}"
        hour = rng.choice(WEEKDAY_SLOT_HOURS)
        slot_start = appt_day.replace(hour=hour, minute=rng.choice([0, 20, 40]), second=0, microsecond=0)

        history = int(np_rng.poisson(1.8))          # patient's past visits
        previous_no_shows = min(history, int(np_rng.poisson(0.25 + 0.30 * history)))
        age = int(np_rng.normal(42, 18))
        age = max(1, min(95, age))
        gender = rng.choices(["F", "M", "O"], weights=[0.52, 0.45, 0.03], k=1)[0]
        distance_band = rng.choices(["NEAR", "MEDIUM", "FAR"], weights=[0.55, 0.32, 0.13], k=1)[0]
        appointment_type = "FOLLOW_UP" if history > 0 and rng.random() < 0.7 else "NEW"
        reminder_sent = int(rng.random() < 0.72)
        booking_lead = (appt_day - booked_at).days
        same_hour_conflict = 1 if rng.random() < 0.05 else 0

        # Latent no-show probability. Longer lead times, prior no-shows,
        # distance, weekends and conflicts increase risk; reminders reduce it.
        logit = (
            -2.85
            + 0.075 * booking_lead
            - 0.15 * history
            + 0.75 * previous_no_shows
            + 0.55 * same_hour_conflict
            + 0.25 * (distance_band == "FAR")
            - 0.75 * reminder_sent
            + 0.15 * max(0, 40 - history * 10) / 10
        )
        if slot_start.weekday() >= 5:
            logit += 0.20
        if hour >= 16:
            logit += 0.20
        p = 1 / (1 + np.exp(-logit))
        no_show = 1 if rng.random() < p else 0

        rows.append(
            {
                "appointment_id": f"APT{index:06d}",
                "patient_key": f"SYN-PAT-{index:06d}",
                "booked_at": booked_at,
                "slot_start": slot_start,
                "department": dept,
                "doctor_id": doctor_id,
                "booking_lead_days": max(0, booking_lead),
                "patient_history_count": history,
                "previous_no_shows": previous_no_shows,
                "age": age,
                "gender": gender,
                "distance_band": distance_band,
                "appointment_type": appointment_type,
                "reminder_sent": reminder_sent,
                "same_hour_conflict": same_hour_conflict,
                "day_of_week": slot_start.strftime("%A"),
                "hour_bucket": ("MORNING" if hour < 12 else "AFTERNOON" if hour < 16 else "EVENING"),
                "month": slot_start.month,
                "is_synthetic": 1,
                "no_show": no_show,
            }
        )

    df = pd.DataFrame(rows, columns=DATASET_COLUMNS)
    # Inject realistic dirt so cleaning and EDA have something to find.
    df.loc[df.sample(frac=0.04, random_state=seed).index, "age"] = np.nan
    df.loc[df.sample(frac=0.03, random_state=seed + 1).index, "booking_lead_days"] = -1
    df.loc[df.sample(frac=0.02, random_state=seed + 2).index, "age"] = 250
    return df
