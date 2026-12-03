"""Weather-based speed reduction and congestion multiplier factors."""

WEATHER_SPEED_FACTORS = {
    "Clear": 1.0,
    "Cloudy": 0.96,
    "Rain": 0.82,
    "Heavy Rain": 0.68,
    "Fog": 0.78,
}


def adjust_speed_for_weather(base_speed_kmph: float, weather_condition: str) -> float:
    factor = WEATHER_SPEED_FACTORS.get(weather_condition or "Clear", 1.0)
    return round(max(5.0, float(base_speed_kmph) * factor), 1)
