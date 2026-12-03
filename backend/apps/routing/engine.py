import heapq
import math
from django.db.models import Avg, Count
from django.utils import timezone

from apps.geospatial.models import City, Location, RoadSegment
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord
from apps.alerts.models import Incident


def _haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _edge_cost(seg_info: dict, criteria: str, penalty_multiplier: float = 1.0) -> float:
    base_time = seg_info["est_time_min"]
    cong = seg_info["congestion_pct"]
    risk = seg_info["risk_score"]
    inc_penalty = 25.0 if seg_info["has_closure"] else (6.0 * seg_info["active_incidents"])

    if criteria == "fastest":
        cost = base_time + inc_penalty
    elif criteria == "lowest_congestion":
        cost = (cong * 0.45) + base_time * 0.5 + inc_penalty
    elif criteria == "safest":
        cost = (risk * 0.55) + base_time * 0.45 + inc_penalty
    else:  # balanced
        cost = base_time * 1.0 + (cong * 0.12) + (risk * 0.14) + inc_penalty

    return max(0.2, cost * penalty_multiplier)


def _dijkstra(adj, start_id, end_id, seg_map, criteria, penalized_seg_ids=None):
    penalized = penalized_seg_ids or set()
    pq = [(0.0, start_id, [])]
    visited = {}

    while pq:
        cost, node, path_edges = heapq.heappop(pq)
        if node == end_id:
            return path_edges
        if node in visited and visited[node] <= cost:
            continue
        visited[node] = cost

        for nbr, seg_id in adj.get(node, []):
            seg_info = seg_map[seg_id]
            mult = 2.6 if seg_id in penalized else 1.0
            edge_w = _edge_cost(seg_info, criteria, mult)
            new_cost = cost + edge_w
            if nbr not in visited or new_cost < visited[nbr]:
                heapq.heappush(pq, (new_cost, nbr, path_edges + [(node, nbr, seg_id)]))
    return None


def _summarize_path(path_edges, seg_map, loc_map, label: str, reason: str):
    total_dist = 0.0
    total_time = 0.0
    cong_vals = []
    risk_vals = []
    coords = []
    segments_used = []
    incident_warnings = []

    for idx, (u, v, seg_id) in enumerate(path_edges):
        info = seg_map[seg_id]
        total_dist += info["length_km"]
        total_time += info["est_time_min"]
        cong_vals.append(info["congestion_pct"])
        risk_vals.append(info["risk_score"])

        seg_coords = info["geometry_coords"] or [
            [loc_map[u].latitude, loc_map[u].longitude],
            [loc_map[v].latitude, loc_map[v].longitude],
        ]
        # Orient polyline from u -> v
        u_lat, u_lng = loc_map[u].latitude, loc_map[u].longitude
        if seg_coords:
            d_start = _haversine_km(u_lat, u_lng, seg_coords[0][0], seg_coords[0][1])
            d_end = _haversine_km(u_lat, u_lng, seg_coords[-1][0], seg_coords[-1][1])
            if d_end < d_start:
                seg_coords = list(reversed(seg_coords))
        if idx > 0 and coords and seg_coords:
            coords.extend(seg_coords[1:])
        else:
            coords.extend(seg_coords)

        if info["active_incidents"] > 0:
            incident_warnings.append(
                f"{info['name']} ({info['active_incidents']} active incident{'s' if info['active_incidents'] > 1 else ''})"
            )

        segments_used.append(
            {
                "id": info["id"],
                "code": info["code"],
                "name": info["name"],
                "length_km": round(info["length_km"], 2),
                "congestion_pct": round(info["congestion_pct"], 1),
                "risk_score": round(info["risk_score"], 1),
                "from_node": loc_map[u].name,
                "to_node": loc_map[v].name,
            }
        )

    avg_cong = round(sum(cong_vals) / max(1, len(cong_vals)), 1)
    avg_risk = round(sum(risk_vals) / max(1, len(risk_vals)), 1)
    cong_level = (
        "Severe"
        if avg_cong >= 78
        else "High"
        if avg_cong >= 58
        else "Moderate"
        if avg_cong >= 35
        else "Low"
    )
    risk_level = (
        "Critical"
        if avg_risk >= 75
        else "High"
        if avg_risk >= 55
        else "Moderate"
        if avg_risk >= 30
        else "Low"
    )

    return {
        "route_label": label,
        "distance_km": round(total_dist, 2),
        "estimated_travel_time_min": round(total_time, 1),
        "travel_time_type": "Model & Historical Estimate (not live GPS feed)",
        "avg_congestion_pct": avg_cong,
        "congestion_level": cong_level,
        "accident_risk_score": avg_risk,
        "accident_risk_exposure": risk_level,
        "incident_warnings": incident_warnings,
        "reason": reason,
        "segments_used": segments_used,
        "polyline_coords": coords,
    }


def compute_route_recommendations(
    *,
    city: City,
    origin: Location,
    destination: Location,
    criteria: str = "balanced",
):
    from apps.ml_models.pipeline import predict_congestion_for_segment

    locations = list(Location.objects.filter(city=city))
    loc_map = {loc.id: loc for loc in locations}
    segments = list(
        RoadSegment.objects.filter(city=city, is_active=True).select_related(
            "start_location", "end_location"
        )
    )

    obs_avg = {
        row["road_segment_id"]: float(row["avg_cong"] or 45.0)
        for row in TrafficObservation.objects.filter(city=city)
        .values("road_segment_id")
        .annotate(avg_cong=Avg("congestion_pct"))
    }
    acc_counts = {
        row["road_segment_id"]: row["cnt"]
        for row in AccidentRecord.objects.filter(city=city)
        .values("road_segment_id")
        .annotate(cnt=Count("id"))
    }
    inc_counts = {}
    closure_segs = set()
    for inc in Incident.objects.filter(city=city).exclude(status__in=["resolved", "dismissed"]):
        if inc.road_segment_id:
            inc_counts[inc.road_segment_id] = inc_counts.get(inc.road_segment_id, 0) + 1
            if inc.incident_type == "road_closure":
                closure_segs.add(inc.road_segment_id)

    now = timezone.localtime(timezone.now())
    adj = {}
    seg_map = {}

    for seg in segments:
        if not seg.start_location_id or not seg.end_location_id:
            continue
        pred = predict_congestion_for_segment(road_segment=seg, target_dt=now)
        cong_pct = (
            float(pred["congestion_pct"])
            if pred.get("model_available")
            else obs_avg.get(seg.id, 45.0)
        )
        eff_speed = max(10.0, seg.speed_limit_kmph * (1.0 - 0.72 * (cong_pct / 100.0)))
        est_time_min = (seg.length_km / eff_speed) * 60.0 + (1.4 if seg.has_signal else 0.3)
        acc_total = acc_counts.get(seg.id, 0)
        risk_score = min(98.0, acc_total * 5.0 + cong_pct * 0.25)

        seg_map[seg.id] = {
            "id": seg.id,
            "code": seg.code,
            "name": seg.name,
            "length_km": seg.length_km,
            "congestion_pct": cong_pct,
            "est_time_min": est_time_min,
            "risk_score": risk_score,
            "active_incidents": inc_counts.get(seg.id, 0),
            "has_closure": seg.id in closure_segs,
            "geometry_coords": seg.geometry_coords,
        }
        adj.setdefault(seg.start_location_id, []).append((seg.end_location_id, seg.id))
        adj.setdefault(seg.end_location_id, []).append((seg.start_location_id, seg.id))

    primary_edges = _dijkstra(adj, origin.id, destination.id, seg_map, criteria)
    if not primary_edges:
        # Fallback direct spatial estimate if disconnected
        dist = round(_haversine_km(origin.latitude, origin.longitude, destination.latitude, destination.longitude) * 1.25, 2)
        return {
            "origin": {"id": origin.id, "name": origin.name, "lat": origin.latitude, "lng": origin.longitude},
            "destination": {"id": destination.id, "name": destination.name, "lat": destination.latitude, "lng": destination.longitude},
            "criteria": criteria,
            "disclaimer": "Estimated travel times use OpenStreetMap road network distances, historical congestion, and ML predictions — not a live GPS feed.",
            "primary_route": {
                "route_label": "Direct Corridor Estimate",
                "distance_km": dist,
                "estimated_travel_time_min": round((dist / 28.0) * 60.0, 1),
                "travel_time_type": "Estimated (no connected graph path)",
                "avg_congestion_pct": 45.0,
                "congestion_level": "Moderate",
                "accident_risk_score": 35.0,
                "accident_risk_exposure": "Moderate",
                "incident_warnings": [],
                "reason": "Direct spatial estimation between selected hubs.",
                "segments_used": [],
                "polyline_coords": [[origin.latitude, origin.longitude], [destination.latitude, destination.longitude]],
            },
            "alternative_routes": [],
        }

    reason_map = {
        "fastest": "Optimizes minimum estimated travel time while penalizing active incidents.",
        "lowest_congestion": "Minimizes predicted corridor congestion exposure across Vijayawada arterials.",
        "safest": "Prioritizes corridors with the lowest historical accident density and risk score.",
        "balanced": "Balances estimated travel time, predicted congestion, and accident-risk exposure.",
    }
    primary = _summarize_path(
        primary_edges,
        seg_map,
        loc_map,
        "Primary Recommended Route",
        reason_map.get(criteria, reason_map["balanced"]),
    )

    alternatives = []
    used_seg_sets = [{e[2] for e in primary_edges}]
    penalized = set(used_seg_sets[0])

    for alt_idx, alt_crit in enumerate(["safest", "lowest_congestion", "fastest"]):
        alt_edges = _dijkstra(adj, origin.id, destination.id, seg_map, alt_crit, penalized_seg_ids=penalized)
        if not alt_edges:
            continue
        edge_set = {e[2] for e in alt_edges}
        if edge_set in used_seg_sets:
            continue
        used_seg_sets.append(edge_set)
        penalized |= edge_set
        alt_reason = (
            "Lower accident-risk corridor diversion avoiding primary bottlenecks."
            if alt_crit == "safest"
            else "Lower predicted congestion bypass corridor."
            if alt_crit == "lowest_congestion"
            else "Fastest bypass corridor alternative."
        )
        alternatives.append(
            _summarize_path(
                alt_edges,
                seg_map,
                loc_map,
                f"Alternative Route {len(alternatives) + 1}",
                alt_reason,
            )
        )
        if len(alternatives) >= 2:
            break

    return {
        "origin": {"id": origin.id, "name": origin.name, "lat": origin.latitude, "lng": origin.longitude},
        "destination": {"id": destination.id, "name": destination.name, "lat": destination.latitude, "lng": destination.longitude},
        "criteria": criteria,
        "disclaimer": "Estimated travel times are computed from OpenStreetMap road geometry, active incident reports, and ML-predicted/historical congestion — not a live real-time traffic feed.",
        "primary_route": primary,
        "alternative_routes": alternatives,
    }
