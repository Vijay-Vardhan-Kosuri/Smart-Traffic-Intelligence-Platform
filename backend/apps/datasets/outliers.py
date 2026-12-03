"""IQR and z-score outlier detection for traffic volume and speed columns."""
import numpy as np
import pandas as pd


def detect_iqr_outliers(series: pd.Series) -> dict:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) < 4:
        return {"outlier_count": 0, "lower_bound": None, "upper_bound": None}
    q1, q3 = float(np.percentile(clean, 25)), float(np.percentile(clean, 75))
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    cnt = int(((clean < low) | (clean > high)).sum())
    return {"outlier_count": cnt, "lower_bound": round(low, 2), "upper_bound": round(high, 2)}


def clip_series_outliers(series: pd.Series) -> pd.Series:
    bounds = detect_iqr_outliers(series)
    if bounds["lower_bound"] is None:
        return series
    return pd.to_numeric(series, errors="coerce").clip(bounds["lower_bound"], bounds["upper_bound"])
