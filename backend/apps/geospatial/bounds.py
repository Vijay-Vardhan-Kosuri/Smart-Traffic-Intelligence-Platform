"""Geographical bounding-box validation for Vijayawada and Andhra Pradesh corridors."""

VIJAYAWADA_BBOX = {
    "min_lat": 16.44,
    "max_lat": 16.58,
    "min_lng": 80.54,
    "max_lng": 80.75,
}


def is_within_vijayawada_bbox(lat: float, lng: float) -> bool:
    return (
        VIJAYAWADA_BBOX["min_lat"] <= lat <= VIJAYAWADA_BBOX["max_lat"]
        and VIJAYAWADA_BBOX["min_lng"] <= lng <= VIJAYAWADA_BBOX["max_lng"]
    )
