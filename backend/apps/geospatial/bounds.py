"""Geographical bounding-box validation for Vijayawada and Andhra Pradesh corridors."""

VIJAYAWADA_BBOX = {
    "min_lat": 16.44,
    "max_lat": 16.58,
    "min_lng": 80.54,
    "max_lng": 80.75,
}

AP_CITY_CENTERS = {
    "Vijayawada": (16.5062, 80.6480),
    "Visakhapatnam": (17.6868, 83.2185),
    "Guntur": (16.3067, 80.4365),
    "Tirupati": (13.6288, 79.4192),
}


def is_within_vijayawada_bbox(lat: float, lng: float) -> bool:
    return (
        VIJAYAWADA_BBOX["min_lat"] <= lat <= VIJAYAWADA_BBOX["max_lat"]
        and VIJAYAWADA_BBOX["min_lng"] <= lng <= VIJAYAWADA_BBOX["max_lng"]
    )


def get_city_center(city_name: str) -> tuple[float, float]:
    return AP_CITY_CENTERS.get(city_name, AP_CITY_CENTERS["Vijayawada"])
