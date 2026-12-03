"""Peak-hour detection and diurnal congestion ratio analytics."""

MORNING_PEAK_HOURS = {8, 9, 10}
EVENING_PEAK_HOURS = {17, 18, 19, 20}


def is_peak_traffic_hour(hour: int) -> bool:
    return hour in MORNING_PEAK_HOURS or hour in EVENING_PEAK_HOURS
