"""Cyclical temporal feature encoding for 24-hour and 7-day traffic patterns."""
import math


def encode_cyclical_hour(hour: int) -> tuple[float, float]:
    angle = 2.0 * math.pi * (hour % 24) / 24.0
    return round(math.sin(angle), 5), round(math.cos(angle), 5)
