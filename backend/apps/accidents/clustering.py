import math
import numpy as np
import geopandas as gpd
from shapely.geometry import MultiPoint, Point, mapping
from sklearn.cluster import DBSCAN, KMeans

from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.geospatial.models import City, RoadSegment


def _compute_haversine_radius_m(center_lat, center_lng, coords):
    if len(coords) <= 1:
        return 250.0
    max_m = 200.0
    for lat, lng in coords:
        dlat = math.radians(lat - center_lat)
        dlng = math.radians(lng - center_lng)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(center_lat))
            * math.cos(math.radians(lat))
            * math.sin(dlng / 2) ** 2
        )
        dist_m = 6371000.0 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        if dist_m > max_m:
            max_m = dist_m
    return round(min(max_m + 80.0, 1400.0), 1)


def detect_accident_hotspots(
    city: City,
    algorithm: str = "DBSCAN",
    eps_km: float = 0.45,
    min_samples: int = 3,
    n_clusters: int = 6,
    severity_filter: str = "",
):
    qs = AccidentRecord.objects.filter(city=city).select_related("road_segment", "location")
    if severity_filter:
        qs = qs.filter(severity=severity_filter)

    records = list(qs)
    if len(records) < 3:
        return []

    coords_deg = np.array([[r.latitude, r.longitude] for r in records])
    gdf = gpd.GeoDataFrame(
        {
            "id": [r.id for r in records],
            "severity": [r.severity for r in records],
            "accident_type": [r.accident_type for r in records],
            "road_segment_id": [r.road_segment_id for r in records],
            "road_segment_name": [
                r.road_segment.name if r.road_segment else "Urban Corridor" for r in records
            ],
            "location_name": [
                r.location.name if r.location else "" for r in records
            ],
        },
        geometry=[Point(r.longitude, r.latitude) for r in records],
        crs="EPSG:4326",
    )

    if algorithm.upper() == "KMEANS":
        k = min(max(2, int(n_clusters)), len(records))
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = model.fit_predict(coords_deg)
    else:
        coords_rad = np.radians(coords_deg)
        eps_rad = eps_km / 6371.0088
        model = DBSCAN(eps=eps_rad, min_samples=max(2, int(min_samples)), metric="haversine")
        labels = model.fit_predict(coords_rad)

    gdf["cluster"] = labels

    # Deactivate prior hotspots for this algorithm & city
    AccidentHotspot.objects.filter(city=city, algorithm=algorithm.upper()).update(is_active=False)

    created_hotspots = []
    unique_labels = sorted([lbl for lbl in set(labels) if lbl != -1])

    for lbl in unique_labels:
        subset = gdf[gdf["cluster"] == lbl]
        if len(subset) == 0:
            continue

        pts = list(subset.geometry)
        mp = MultiPoint(pts)
        centroid = mp.centroid
        center_lat = round(float(centroid.y), 6)
        center_lng = round(float(centroid.x), 6)

        hull = mp.convex_hull.buffer(0.0018)
        polygon_geojson = mapping(hull)

        acc_count = int(len(subset))
        fatal_count = int((subset["severity"] == "Fatal").sum())
        severe_count = int((subset["severity"] == "Severe").sum())
        moderate_count = int((subset["severity"] == "Moderate").sum())

        weighted = fatal_count * 4.5 + severe_count * 2.5 + moderate_count * 1.4 + acc_count * 0.9
        risk_score = round(min(99.0, weighted * 3.1), 1)
        risk_category = (
            "Critical"
            if risk_score >= 75 or fatal_count >= 2
            else "High"
            if risk_score >= 50
            else "Moderate"
            if risk_score >= 28
            else "Low"
        )

        top_seg_id = subset["road_segment_id"].mode().iloc[0]
        top_seg_name = subset["road_segment_name"].mode().iloc[0]
        top_loc_name = subset["location_name"].replace("", np.nan).dropna()
        loc_prefix = top_loc_name.mode().iloc[0] if len(top_loc_name) else top_seg_name
        dom_type = subset["accident_type"].mode().iloc[0]
        radius_m = _compute_haversine_radius_m(
            center_lat,
            center_lng,
            [(p.y, p.x) for p in pts],
        )

        seg_obj = RoadSegment.objects.filter(id=int(top_seg_id)).first() if top_seg_id else None
        hotspot = AccidentHotspot.objects.create(
            city=city,
            road_segment=seg_obj,
            name=f"{loc_prefix} Hotspot Cluster #{lbl + 1}",
            algorithm=algorithm.upper(),
            cluster_label=int(lbl),
            center_lat=center_lat,
            center_lng=center_lng,
            radius_meters=radius_m,
            accident_count=acc_count,
            fatal_count=fatal_count,
            severe_count=severe_count,
            risk_score=risk_score,
            risk_category=risk_category,
            dominant_accident_type=dom_type,
            polygon_geojson=polygon_geojson,
            is_active=True,
        )
        created_hotspots.append(hotspot)

    return created_hotspots
