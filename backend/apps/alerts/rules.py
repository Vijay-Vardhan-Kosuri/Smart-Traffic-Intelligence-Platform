"""Automated congestion and hotspot alert threshold evaluation rules."""

DEFAULT_CONGESTION_ALERT_PCT = 75.0
DEFAULT_CRITICAL_RISK_SCORE = 75.0


def should_trigger_congestion_alert(congestion_pct: float, threshold: float = DEFAULT_CONGESTION_ALERT_PCT) -> bool:
    return float(congestion_pct) >= float(threshold)


def classify_alert_severity(congestion_pct: float) -> str:
    if congestion_pct >= 85.0:
        return "critical"
    if congestion_pct >= 72.0:
        return "high"
    if congestion_pct >= 55.0:
        return "medium"
    return "low"
