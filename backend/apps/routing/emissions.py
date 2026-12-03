"""Estimated fuel and CO2 comparison helper for primary vs alternative routes."""

AVG_GRAMS_CO2_PER_KM = 142.0


def estimate_route_co2_kg(distance_km: float, avg_congestion_pct: float) -> float:
    congestion_multiplier = 1.0 + 0.35 * (max(0.0, min(100.0, avg_congestion_pct)) / 100.0)
    grams = distance_km * AVG_GRAMS_CO2_PER_KM * congestion_multiplier
    return round(grams / 1000.0, 3)
