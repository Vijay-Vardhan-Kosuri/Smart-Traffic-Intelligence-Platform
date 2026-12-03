"""Composite severity weighting for road-segment safety risk scoring."""

SEVERITY_WEIGHTS = {
    "Fatal": 4.5,
    "Severe": 2.5,
    "Moderate": 1.4,
    "Minor": 0.9,
}


def compute_weighted_severity(fatal: int, severe: int, moderate: int, minor: int) -> float:
    return round(
        fatal * SEVERITY_WEIGHTS["Fatal"]
        + severe * SEVERITY_WEIGHTS["Severe"]
        + moderate * SEVERITY_WEIGHTS["Moderate"]
        + minor * SEVERITY_WEIGHTS["Minor"],
        2,
    )
