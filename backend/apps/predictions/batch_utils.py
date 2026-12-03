"""Batch sorting and top-N corridor ranking helpers for prediction results."""


def sort_corridors_by_risk(rows: list[dict], top_n: int = 10) -> list[dict]:
    ordered = sorted(rows, key=lambda r: r.get("risk_score", 0.0), reverse=True)
    return ordered[:top_n]
