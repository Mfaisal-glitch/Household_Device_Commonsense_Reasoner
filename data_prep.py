"""
Dataset preparation for the Household Device Commonsense Reasoner (KRR-A39).

Dataset : UCI "Appliances Energy Prediction" (dataset id 374)
          https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction
File    : data/energydata_complete.csv  (19,735 rows, 10-minute resolution,
          11 Jan 2016 -> 27 May 2016, one low-energy house in Belgium)

Steps (all documented and reproducible):
  1. Load and type-convert (the raw CSV pads numbers with blanks).
  2. Clean: sort by time, drop duplicate timestamps, check gaps / NaN / negatives.
  3. Drop rv1 / rv2 (random-variable columns supplied by the data owners).
  4. Derive calendar features (hour, weekday, weekend, day period).
  5. Derive the kitchen-humidity-change feature (RH_1 difference) used as a
     cooking proxy.
  6. Chronological 80/20 train/test split (no shuffling -> no leakage).
  7. Discretise the Appliances load (Wh per 10 min) into four symbolic device
     states using TRAIN percentiles only: STANDBY / NORMAL / HIGH / SURGE.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

STATES = ["STANDBY", "NORMAL", "HIGH", "SURGE"]
PERIODS = ["NIGHT", "MORNING", "DAY", "EVENING"]
PLAUSIBLE_MAX_WH = 2000.0          # physical sanity bound for one 10-min reading
DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "energydata_complete.csv"


def period_of(hour: int) -> str:
    """Map an hour of day to a coarse day period."""
    if hour < 6:
        return "NIGHT"
    if hour < 12:
        return "MORNING"
    if hour < 18:
        return "DAY"
    return "EVENING"


def is_plausible(value: float) -> bool:
    """Sensor plausibility test used by the sensor-fault exception."""
    return (value is not None) and (not np.isnan(value)) and (0.0 <= value <= PLAUSIBLE_MAX_WH)


def load_raw(path: Path | str | None = None) -> pd.DataFrame:
    path = Path(path) if path else DEFAULT_CSV
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Download energydata_complete.csv from "
            "https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction "
            "and place it in the data/ folder."
        )
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df["date"] = pd.to_datetime(df["date"])
    for c in df.columns:
        if c != "date":
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def clean(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    """Clean the raw frame and return a data-quality report."""
    rep: Dict = {"rows_raw": int(len(df)), "columns_raw": int(df.shape[1])}
    df = df.sort_values("date").reset_index(drop=True)
    rep["duplicate_timestamps"] = int(df["date"].duplicated().sum())
    df = df.drop_duplicates("date").reset_index(drop=True)
    rep["missing_values"] = int(df.isna().sum().sum())
    if rep["missing_values"]:
        df = df.interpolate(limit_direction="both")
    rep["negative_appliance_values"] = int((df["Appliances"] < 0).sum())
    df["Appliances"] = df["Appliances"].clip(lower=0)
    gaps = df["date"].diff().dropna()
    rep["time_gaps_not_10min"] = int((gaps != pd.Timedelta(minutes=10)).sum())
    rep["date_start"] = str(df["date"].iloc[0])
    rep["date_end"] = str(df["date"].iloc[-1])
    df = df.drop(columns=[c for c in ("rv1", "rv2") if c in df.columns])
    rep["columns_dropped"] = ["rv1", "rv2"]
    rep["rows_clean"] = int(len(df))
    rep["appliances_min"] = float(df["Appliances"].min())
    rep["appliances_max"] = float(df["Appliances"].max())
    rep["appliances_mean"] = float(df["Appliances"].mean())
    rep["appliances_median"] = float(df["Appliances"].median())
    return df, rep


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hour"] = df["date"].dt.hour
    df["weekday"] = df["date"].dt.dayofweek
    df["weekend"] = df["weekday"] >= 5
    df["period"] = df["hour"].map(period_of)
    df["lights_on"] = df["lights"] > 0
    df["rh1_delta"] = df["RH_1"].diff().fillna(0.0)
    return df


def split_train_test(df: pd.DataFrame, train_frac: float = 0.8):
    cut = int(len(df) * train_frac)
    return df.iloc[:cut].copy(), df.iloc[cut:].copy()


def fit_thresholds(train: pd.DataFrame) -> Dict[str, float]:
    """State thresholds from TRAIN percentiles (P25 / P75 / P95) and RH rise threshold."""
    a = train["Appliances"]
    return {
        "p25": float(a.quantile(0.25)),
        "p75": float(a.quantile(0.75)),
        "p95": float(a.quantile(0.95)),
        "rh_rise": float(train["rh1_delta"].quantile(0.90)),
    }


def to_state(value: float, th: Dict[str, float]) -> str:
    if value <= th["p25"]:
        return "STANDBY"
    if value <= th["p75"]:
        return "NORMAL"
    if value <= th["p95"]:
        return "HIGH"
    return "SURGE"


def add_states(df: pd.DataFrame, th: Dict[str, float]) -> pd.DataFrame:
    df = df.copy()
    df["state"] = df["Appliances"].map(lambda v: to_state(v, th))
    df["rh_rising"] = df["rh1_delta"] > th["rh_rise"]
    return df


def prepare(path: Path | str | None = None):
    """Full pipeline -> (full, train, test, thresholds, quality_report)."""
    raw = load_raw(path)
    df, rep = clean(raw)
    df = add_features(df)
    train, test = split_train_test(df)
    th = fit_thresholds(train)
    full = add_states(df, th)
    train = full.iloc[: len(train)].copy()
    test = full.iloc[len(train):].copy()
    rep.update({"train_rows": len(train), "test_rows": len(test), "thresholds": th})
    return full, train, test, th, rep


if __name__ == "__main__":
    full, train, test, th, rep = prepare()
    for k, v in rep.items():
        print(f"{k:28s}: {v}")
    print(full["state"].value_counts())
