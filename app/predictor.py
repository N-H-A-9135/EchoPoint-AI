"""Loads the models saved by the notebook and makes predictions for the app."""

import json
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from features import FEATURES, ROOT, prepare

CLUSTER_NAMES = {0: "Sewing with style changes", 1: "Finishing team",
                 2: "Standard sewing", 3: "Idle-time day"}


@lru_cache(maxsize=1)
def models():
    folder = ROOT / "models"
    return (joblib.load(folder / "classifier.joblib"),
            joblib.load(folder / "regressor.joblib"),
            joblib.load(folder / "kmeans.joblib"),
            json.loads((folder / "metadata.json").read_text()))


def risk_level(probability):
    if probability < 0.5:
        return "High"
    return "Medium" if probability < 0.75 else "Low"


def predict(raw):
    """raw: DataFrame in the original UCI format -> raw + prediction columns."""
    clf, reg, km, _ = models()
    df = prepare(raw)
    out = raw.copy()
    out["probability_met_target"] = clf.predict_proba(df[FEATURES])[:, 1]
    out["predicted_productivity"] = reg.predict(df[FEATURES])
    values = np.log1p(df[km["columns"]].astype(float))
    clusters = km["kmeans"].predict(km["scaler"].transform(values))
    out["work_profile"] = [CLUSTER_NAMES.get(c, str(c)) for c in clusters]
    out["risk"] = [risk_level(p) for p in out["probability_met_target"]]
    return out


def tips(row):
    """Simple advice based on what the analysis found."""
    t = []
    if row["no_of_style_change"] > 0:
        t.append("A style change is planned – teams with style changes reach on average 0.63 instead of 0.75. "
                 "Plan extra time for the changeover or a lower target.")
    if row["idle_time"] > 0:
        t.append("Idle time is expected – check machines and material supply before the shift.")
    if row["incentive"] == 0:
        t.append("No incentive is set. Days with an incentive met the target in 91 % of cases, without only 55 %.")
    if row["department"] == "finishing":
        t.append("Finishing results vary a lot from day to day – follow the team during the day.")
    if row["targeted_productivity"] >= 0.8 and row["no_of_style_change"] > 0:
        t.append("A target of 0.80 together with a style change is ambitious.")
    return t or ["No special risk factors in this plan."]


def history():
    return pd.read_csv(ROOT / "data" / "clean_garment.csv", parse_dates=["date"])
