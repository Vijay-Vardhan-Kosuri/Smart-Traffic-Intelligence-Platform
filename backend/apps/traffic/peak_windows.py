"""Peak-hour detection and diurnal congestion ratio analytics."""

MORNING_PEAK_HOURS = {8, 9, 10}
EVENING_PEAK_HOURS = {17, 18, 19, 20}


def is_peak_traffic_hour(hour: int) -> bool:
    return hour in MORNING_PEAK_HOURS or hour in EVENING_PEAK_HOURS


def compute_peak_to_offpeak_ratio(hourly_volumes: dict[int, float]) -> float:
    peak_vals = [v for h, v in hourly_volumes.items() if is_peak_traffic_hour(h)]
    offpeak_vals = [v for h, v in hourly_volumes.items() if not is_peak_traffic_hour(h)]
    if not peak_vals or not offpeak_vals:
        return 1.0
    avg_peak = sum(peak_vals) / len(peak_vals)
    avg_off = max(1.0, sum(offpeak_vals) / len(offpeak_vals))
    return round(avg_peak / avg_off, 2)
