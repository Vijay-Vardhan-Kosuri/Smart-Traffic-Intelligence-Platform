"""Expanding-window TimeSeriesSplit cross-validation helper."""
import numpy as np
from sklearn.model_selection import TimeSeriesSplit


def get_timeseries_cv_folds(n_samples: int, n_splits: int = 4) -> list[tuple[list[int], list[int]]]:
    splits = min(n_splits, max(2, n_samples // 10))
    tscv = TimeSeriesSplit(n_splits=splits)
    return [(tr.tolist(), te.tolist()) for tr, te in tscv.split(range(n_samples))]


def summarize_cv_scores(fold_scores: list[float]) -> dict:
    arr = np.asarray(fold_scores, dtype=float)
    return {"mean": round(float(arr.mean()), 4), "std": round(float(arr.std()), 4)}
