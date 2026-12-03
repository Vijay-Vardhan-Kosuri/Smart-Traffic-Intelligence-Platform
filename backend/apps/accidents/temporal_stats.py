"""Daylight vs nighttime lighting risk comparison utilities."""


def compute_lighting_risk_split(records: list[dict]) -> dict:
    daylight = sum(1 for r in records if r.get("lighting_condition") == "Daylight")
    dark_lit = sum(1 for r in records if r.get("lighting_condition") == "Dark - Lit")
    dark_poor = sum(1 for r in records if r.get("lighting_condition") == "Dark - Poorly Lit")
    total = max(1, len(records))
    return {
        "daylight_pct": round((daylight / total) * 100, 1),
        "dark_lit_pct": round((dark_lit / total) * 100, 1),
        "dark_poorly_lit_pct": round((dark_poor / total) * 100, 1),
    }
