"""Expected column schemas and numeric constraints per uploaded dataset category."""

DATASET_SCHEMAS = {
    "historical_traffic": {
        "required": ["observed_at", "vehicle_count", "avg_speed_kmph"],
        "numeric": ["vehicle_count", "avg_speed_kmph", "congestion_pct"],
    },
    "accident_records": {
        "required": ["occurred_at", "latitude", "longitude", "severity"],
        "numeric": ["latitude", "longitude", "casualties", "injuries"],
    },
}


def get_schema_definition(dataset_type: str) -> dict:
    return DATASET_SCHEMAS.get(dataset_type, {"required": [], "numeric": []})
