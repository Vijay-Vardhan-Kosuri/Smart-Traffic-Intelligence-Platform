"""Standardized congestion percentage thresholds for Vijayawada corridors."""


def classify_congestion_level(congestion_pct: float) -> str:
    if congestion_pct >= 78.0:
        return "Severe"
    if congestion_pct >= 58.0:
        return "High"
    if congestion_pct >= 35.0:
        return "Moderate"
    return "Low"
