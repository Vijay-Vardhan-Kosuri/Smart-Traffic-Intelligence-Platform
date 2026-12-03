"""Regression evaluation metrics wrapper for congestion prediction models."""
import math
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def evaluate_regression_predictions(y_true, y_pred) -> dict:
    mae = round(float(mean_absolute_error(y_true, y_pred)), 3)
    mse = round(float(mean_squared_error(y_true, y_pred)), 3)
    rmse = round(float(math.sqrt(mse)), 3)
    r2 = round(float(r2_score(y_true, y_pred)), 4)
    max_abs_err = round(float(np.max(np.abs(np.asarray(y_true) - np.asarray(y_pred)))), 3)
    return {"mae": mae, "mse": mse, "rmse": rmse, "r2": r2, "max_abs_error": max_abs_err}
