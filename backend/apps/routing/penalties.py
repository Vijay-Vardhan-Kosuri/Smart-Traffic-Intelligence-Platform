"""Signal delay and incident/closure penalty multipliers for Dijkstra routing."""

CLOSURE_PENALTY_MINUTES = 25.0
INCIDENT_PENALTY_MINUTES = 6.0
SIGNAL_DELAY_MINUTES = 1.4
FREE_FLOW_DELAY_MINUTES = 0.3


def compute_incident_penalty(active_incidents: int, has_closure: bool) -> float:
    if has_closure:
        return CLOSURE_PENALTY_MINUTES
    return round(max(0, active_incidents) * INCIDENT_PENALTY_MINUTES, 1)


def estimate_junction_delay(has_signal: bool) -> float:
    return SIGNAL_DELAY_MINUTES if has_signal else FREE_FLOW_DELAY_MINUTES
