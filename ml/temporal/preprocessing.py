"""Leak-safe temporal loading, feature construction, and chronological splits."""
from pathlib import Path
import numpy as np
import pandas as pd


def load_daily_csv(path):
    df = pd.read_csv(path)
    date_col = "datetime" if "datetime" in df.columns else "date"
    df["timestamp"] = pd.to_datetime(df[date_col], errors="raise")
    df = df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)
    return df


def build_observation_features(df):
    """Construct features using only values at or before the issue date.

    The supplied interpolation, anomaly, and rolling columns are deliberately
    ignored because their provenance is not guaranteed to be issue-time safe.
    """
    out = pd.DataFrame({"timestamp": df["timestamp"]})
    out["water_level_m"] = pd.to_numeric(df["water_level_m"], errors="coerce")
    rain = pd.to_numeric(df.get("rainfall_mm"), errors="coerce")
    if rain.isna().all() and "era5_mm" in df:
        rain = pd.to_numeric(df["era5_mm"], errors="coerce")
    out["rainfall_mm"] = rain
    out["rain_lag1"] = rain.shift(1)
    out["rain_lag2"] = rain.shift(2)
    out["rain_rolling3"] = rain.rolling(3, min_periods=3).mean()
    out["rain_rolling7"] = rain.rolling(7, min_periods=7).sum()
    out["level_lag1"] = out["water_level_m"].shift(1)
    out["level_lag2"] = out["water_level_m"].shift(2)
    out["month_sin"] = np.sin(2 * np.pi * out.timestamp.dt.month / 12)
    out["month_cos"] = np.cos(2 * np.pi * out.timestamp.dt.month / 12)
    return out


def chronological_split(df, train_fraction=.70, validation_fraction=.15):
    n = len(df)
    a = int(n * train_fraction)
    b = a + int(n * validation_fraction)
    return df.iloc[:a].copy(), df.iloc[a:b].copy(), df.iloc[b:].copy()


def make_supervised(df, horizon, sequence_length, feature_names):
    rows = []
    values = df[feature_names].to_numpy(dtype=np.float64)
    target = df["water_level_m"].to_numpy(dtype=np.float64)
    for end in range(sequence_length - 1, len(df) - horizon):
        x = values[end - sequence_length + 1:end + 1]
        y = target[end + horizon]
        if np.isfinite(x).all() and np.isfinite(y):
            rows.append((x, y, df.timestamp.iloc[end], df.timestamp.iloc[end + horizon]))
    if not rows:
        return np.empty((0, sequence_length, len(feature_names))), np.empty(0), []
    return np.stack([r[0] for r in rows]), np.array([r[1] for r in rows]), [(r[2], r[3]) for r in rows]
