"""Composite Corridor Mobility Index (0-100) combining speed efficiency and congestion."""


def compute_corridor_mobility_index(avg_speed_kmph: float, speed_limit_kmph: float, congestion_pct: float) -> float:
    speed_ratio = min(1.0, max(0.0, avg_speed_kmph / max(1.0, speed_limit_kmph)))
    free_flow_component = speed_ratio * 50.0
    congestion_component = max(0.0, (100.0 - congestion_pct) * 0.5)
    return round(free_flow_component + congestion_component, 1)
