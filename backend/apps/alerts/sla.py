"""Incident SLA priority thresholds and escalation utilities."""
from datetime import timedelta

INCIDENT_SLA_MINUTES = {
    "critical": 20,
    "high": 45,
    "medium": 120,
    "low": 360,
}


def get_sla_deadline(created_at, priority: str):
    minutes = INCIDENT_SLA_MINUTES.get((priority or "medium").lower(), 120)
    return created_at + timedelta(minutes=minutes)
