"""GeoJSON FeatureCollection builders for Leaflet road segments and hotspots."""


def segments_to_feature_collection(segments: list[dict]) -> dict:
    features = []
    for seg in segments:
        coords = [[lng, lat] for lat, lng in (seg.get("geometry_coords") or [])]
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": seg.get("id"),
                    "code": seg.get("code"),
                    "name": seg.get("name"),
                    "congestion_category": seg.get("congestion_category"),
                    "risk_category": seg.get("risk_category"),
                },
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        )
    return {"type": "FeatureCollection", "features": features}
