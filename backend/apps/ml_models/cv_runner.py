"""Expanding-window TimeSeriesSplit cross-validation helper."""
from sklearn.model_selection import TimeSeriesSplit


def get_timeseries_cv_folds(n_samples: int, n_splits: int = 4) -> list[tuple[list[int], list[int]]]:
    splits = min(n_splits, max(2, n_samples // 10))
    tscv = TimeSeriesSplit(n_splits=splits)
    return [(tr.tolist(), te.tolist()) for tr, te in tscv.split(range(n_samples))]
