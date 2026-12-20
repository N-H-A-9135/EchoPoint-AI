"""Data preparation shared by the EchoPoint AI app.

The steps are the same as in the notebook (section 3), so the saved models
get their input in exactly the same form as during training.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Saturday", "Sunday"]
NUMERIC = ["targeted_productivity", "smv", "wip", "over_time", "incentive", "idle_time",
           "idle_men", "no_of_style_change", "no_of_workers", "month", "week",
           "smv_per_worker", "overtime_per_worker", "has_incentive", "had_idle_time"]
CATEGORICAL = ["department", "day", "team"]
FEATURES = NUMERIC + CATEGORICAL
RAW_COLUMNS = ["date", "department", "team", "targeted_productivity", "smv", "wip", "over_time",
               "incentive", "idle_time", "idle_men", "no_of_style_change", "no_of_workers"]


def week_of_month(day_of_month):
    # the original data calls this "quarter": days 1-7 = 1, 8-14 = 2, ..., 29-31 = 5
    return np.minimum((np.asarray(day_of_month) - 1) // 7 + 1, 5)


def prepare(raw):
    """Turn rows in the original UCI format into model features."""
    missing = [c for c in RAW_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    df = raw.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["department"] = df["department"].astype(str).str.strip().str.lower().replace("sweing", "sewing")
    df["wip"] = pd.to_numeric(df["wip"], errors="coerce").fillna(0)
    df["day"] = df["date"].dt.day_name()
    df["month"] = df["date"].dt.month
    df["week"] = week_of_month(df["date"].dt.day)
    df["smv_per_worker"] = df["smv"] / df["no_of_workers"]
    df["overtime_per_worker"] = df["over_time"] / df["no_of_workers"]
    df["has_incentive"] = (df["incentive"] > 0).astype(int)
    df["had_idle_time"] = (df["idle_time"] > 0).astype(int)
    df["team"] = df["team"].astype(int).astype(str)
    return df


def load_history():
    path = ROOT / "data" / "clean_garment.csv"
    return pd.read_csv(path, parse_dates=["date"])
