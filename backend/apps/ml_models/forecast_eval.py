"""Time-series evaluation metrics for peak traffic forecasting models."""
import math
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error


def evaluate_forecast_series(y_true, y_pred) -> dict:
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    denom = np.where(yt == 0, 1.0, yt)
    return {
        "mae": round(float(mean_absolute_error(yt, yp)), 2),
        "rmse": round(float(math.sqrt(mean_squared_error(yt, yp))), 2),
        "mape": round(float(np.mean(np.abs((yt - yp) / denom)) * 100.0), 2),
    }
