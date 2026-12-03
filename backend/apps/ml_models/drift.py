"""Feature mean-shift drift detector comparing training baseline vs inference inputs."""
import numpy as np


def compute_mean_shift_z(baseline_values: list[float], recent_values: list[float]) -> float:
    b = np.asarray(baseline_values, dtype=float)
    r = np.asarray(recent_values, dtype=float)
    std = float(b.std()) or 1.0
    return round(abs(float(r.mean()) - float(b.mean())) / std, 3)
