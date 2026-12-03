"""Cyclical temporal feature encoding for 24-hour and 7-day traffic patterns."""
import math


def encode_cyclical_hour(hour: int) -> tuple[float, float]:
    angle = 2.0 * math.pi * (hour % 24) / 24.0
    return round(math.sin(angle), 5), round(math.cos(angle), 5)


def encode_cyclical_weekday(day_of_week: int) -> tuple[float, float]:
    angle = 2.0 * math.pi * (day_of_week % 7) / 7.0
    return round(math.sin(angle), 5), round(math.cos(angle), 5)
