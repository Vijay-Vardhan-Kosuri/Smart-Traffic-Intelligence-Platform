"""95% prediction interval calculation for time-series traffic forecasts."""


def compute_forecast_bounds(point_forecast: float, residual_std: float, horizon_step: int = 0) -> tuple[float, float]:
    margin = 1.96 * max(10.0, float(residual_std)) * (1.0 + 0.015 * min(horizon_step, 48))
    lower = round(max(0.0, point_forecast - margin), 1)
    upper = round(point_forecast + margin, 1)
    return lower, upper
