import math
import re
from django.db.models import Avg, Count, Max
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.geospatial.models import City, Location, RoadSegment
from apps.traffic.models import TrafficObservation
from apps.traffic.serializers import TrafficObservationSerializer
from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.ml_models.models import ModelVersion
from apps.routing.engine import compute_route_recommendations


def _haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class TrafficObservationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrafficObservation.objects.select_related(
        "city", "road_segment", "location"
    ).all()
    serializer_class = TrafficObservationSerializer
    permission_classes = [AllowAny]
    filterset_fields = [
        "city",
        "road_segment",
        "congestion_level",
        "is_weekend",
        "is_holiday",
        "hour_of_day",
        "day_of_week",
        "data_source_type",
    ]
    search_fields = ["road_segment__name", "road_segment__code", "location__name"]

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        if date_from:
            qs = qs.filter(observed_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(observed_at__date__lte=date_to)
        return qs


class TrafficAutocompleteView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        city_id = request.query_params.get("city_id")
        locs = Location.objects.select_related("city")
        segs = RoadSegment.objects.select_related("city")
        if city_id:
            locs = locs.filter(city_id=city_id)
            segs = segs.filter(city_id=city_id)
        if q:
            locs = locs.filter(name__icontains=q)
            segs = segs.filter(name__icontains=q)
        else:
            locs = locs.filter(is_popular_search=True)

        results = []
        for loc in locs[:8]:
            results.append(
                {
                    "type": "location",
                    "id": loc.id,
                    "label": loc.name,
                    "sublabel": f"{loc.locality_type} · {loc.zone_name} · {loc.city.name}",
                    "lat": loc.latitude,
                    "lng": loc.longitude,
                    "city_id": loc.city_id,
                }
            )
        for seg in segs[:6]:
            results.append(
                {
                    "type": "segment",
                    "id": seg.id,
                    "label": seg.name,
                    "sublabel": f"{seg.code} · {seg.road_type} · {seg.city.name}",
                    "lat": (seg.start_lat + seg.end_lat) / 2,
                    "lng": (seg.start_lng + seg.end_lng) / 2,
                    "city_id": seg.city_id,
                }
            )
        return Response({"suggestions": results})


class TrafficIntelligenceSearchView(APIView):
    """
    Ahrefs Traffic Checker-style analytical search endpoint.
    Accepts `q` (city, locality, road name, junction, segment code, or 'lat,lng'),
    plus optional `city_id`, `date_from`, `date_to`, `hour`.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        from apps.ml_models.pipeline import predict_congestion_for_segment, predict_accident_risk_for_segment

        q = (request.query_params.get("q") or "Benz Circle").strip()
        city_id = request.query_params.get("city_id")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first() or City.objects.first()
        )
        if not city:
            return Response({"found": False, "message": "No active city configured."}, status=404)

        matched_location = None
        matched_segment = None
        coord_match = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$", q)

        if coord_match:
            lat = float(coord_match.group(1))
            lng = float(coord_match.group(2))
            best_dist = 1e9
            for loc in Location.objects.filter(city=city):
                d = _haversine_km(lat, lng, loc.latitude, loc.longitude)
                if d < best_dist:
                    best_dist = d
                    matched_location = loc
        else:
            matched_location = (
                Location.objects.filter(city=city, name__iexact=q).first()
                or Location.objects.filter(city=city, name__icontains=q).first()
            )
            matched_segment = (
                RoadSegment.objects.filter(city=city, code__iexact=q).first()
                or RoadSegment.objects.filter(city=city, name__icontains=q).first()
            )
            if not matched_location and not matched_segment:
                city_match = City.objects.filter(name__icontains=q).first()
                if city_match:
                    city = city_match
                    matched_location = Location.objects.filter(city=city).first()

        if matched_location and not matched_segment:
            matched_segment = (
                RoadSegment.objects.filter(city=city, start_location=matched_location).first()
                or RoadSegment.objects.filter(city=city, end_location=matched_location).first()
            )
        if matched_segment and not matched_location:
            matched_location = matched_segment.start_location or matched_segment.end_location

        if not matched_segment:
            matched_segment = RoadSegment.objects.filter(city=city).first()
        if not matched_location:
            matched_location = Location.objects.filter(city=city).first()

        if not matched_segment:
            return Response({"found": False, "message": f"No road segments found for '{q}'."}, status=404)

        obs_qs = TrafficObservation.objects.filter(road_segment=matched_segment)
        if date_from:
            obs_qs = obs_qs.filter(observed_at__date__gte=date_from)
        if date_to:
            obs_qs = obs_qs.filter(observed_at__date__lte=date_to)

        latest_obs = obs_qs.order_by("-observed_at").first()
        agg = obs_qs.aggregate(
            avg_congestion=Avg("congestion_pct"),
            avg_speed=Avg("avg_speed_kmph"),
            avg_volume=Avg("vehicle_count"),
            max_congestion=Max("congestion_pct"),
            observation_count=Count("id"),
        )

        # Hourly profile
        hourly_rows = (
            obs_qs.values("hour_of_day")
            .annotate(
                avg_volume=Avg("vehicle_count"),
                avg_congestion=Avg("congestion_pct"),
                avg_speed=Avg("avg_speed_kmph"),
            )
            .order_by("hour_of_day")
        )
        hourly_profile = [
            {
                "hour": f"{row['hour_of_day']:02d}:00",
                "hour_num": row["hour_of_day"],
                "avg_volume": round(row["avg_volume"] or 0),
                "avg_congestion": round(row["avg_congestion"] or 0, 1),
                "avg_speed": round(row["avg_speed"] or 0, 1),
            }
            for row in hourly_rows
        ]
        peak_hours = sorted(
            hourly_profile, key=lambda x: x["avg_congestion"], reverse=True
        )[:3]

        # Recent daily trend
        daily_map = {}
        for obs in obs_qs.order_by("-observed_at")[:240]:
            d_str = obs.observed_at.strftime("%Y-%m-%d")
            bucket = daily_map.setdefault(d_str, {"cong": [], "vol": [], "spd": []})
            bucket["cong"].append(obs.congestion_pct)
            bucket["vol"].append(obs.vehicle_count)
            bucket["spd"].append(obs.avg_speed_kmph)

        daily_trend = [
            {
                "date": d_str,
                "avg_congestion": round(sum(v["cong"]) / len(v["cong"]), 1),
                "avg_volume": round(sum(v["vol"]) / len(v["vol"])),
                "avg_speed": round(sum(v["spd"]) / len(v["spd"]), 1),
            }
            for d_str, v in sorted(daily_map.items())[-14:]
        ]

        # ML Congestion Prediction (from actual active trained model)
        now = timezone.localtime(timezone.now())
        cong_prediction = predict_congestion_for_segment(
            road_segment=matched_segment,
            target_dt=now,
            weather_condition=latest_obs.weather_condition if latest_obs else "Clear",
            is_holiday=False,
        )

        # ML Accident Risk Prediction (from actual active trained model)
        risk_prediction = predict_accident_risk_for_segment(
            road_segment=matched_segment,
            target_dt=now,
            weather_condition=latest_obs.weather_condition if latest_obs else "Clear",
        )

        # Accident history (privacy/RBAC aware: hide sensitive details from anonymous or public_user)
        user = request.user
        can_view_sensitive = (
            user
            and user.is_authenticated
            and (
                user.is_superuser
                or (
                    user.role
                    and user.role.slug
                    in ("super_admin", "road_safety_analyst", "data_scientist")
                )
            )
        )
        acc_qs = AccidentRecord.objects.filter(road_segment=matched_segment)
        acc_by_severity = list(
            acc_qs.values("severity").annotate(count=Count("id")).order_by("-count")
        )
        acc_summary = {
            "total_accidents": acc_qs.count(),
            "by_severity": acc_by_severity,
            "recent_records": [
                {
                    "id": a.id,
                    "occurred_at": a.occurred_at,
                    "severity": a.severity,
                    "accident_type": a.accident_type,
                    "road_condition": a.road_condition,
                    "weather_condition": a.weather_condition,
                    "casualties": a.casualties if can_view_sensitive else None,
                    "injuries": a.injuries if can_view_sensitive else None,
                    "contributing_factor": a.contributing_factor if can_view_sensitive else "Restricted (Analyst Access)",
                    "data_source_type": a.data_source_type,
                }
                for a in acc_qs.order_by("-occurred_at")[:8]
            ],
        }

        # Nearby high-risk locations / hotspots
        center_lat = matched_location.latitude if matched_location else matched_segment.start_lat
        center_lng = matched_location.longitude if matched_location else matched_segment.start_lng
        nearby_hotspots = []
        for h in AccidentHotspot.objects.filter(city=city, is_active=True):
            dist = _haversine_km(center_lat, center_lng, h.center_lat, h.center_lng)
            nearby_hotspots.append(
                {
                    "id": h.id,
                    "name": h.name,
                    "distance_km": round(dist, 2),
                    "accident_count": h.accident_count,
                    "risk_score": round(h.risk_score, 1),
                    "risk_category": h.risk_category,
                    "center_lat": h.center_lat,
                    "center_lng": h.center_lng,
                }
            )
        nearby_hotspots = sorted(nearby_hotspots, key=lambda x: x["distance_km"])[:4]

        # Alternative route suggestion from matched location to another major hub
        alt_routes = None
        if matched_location:
            dest = (
                Location.objects.filter(city=city, is_popular_search=True)
                .exclude(id=matched_location.id)
                .first()
            )
            if dest:
                alt_routes = compute_route_recommendations(
                    city=city,
                    origin=matched_location,
                    destination=dest,
                    criteria="balanced",
                )

        return Response(
            {
                "found": True,
                "query": q,
                "city": {"id": city.id, "name": city.name, "state": city.state},
                "matched_location": {
                    "id": matched_location.id,
                    "name": matched_location.name,
                    "locality_type": matched_location.locality_type,
                    "zone_name": matched_location.zone_name,
                    "latitude": matched_location.latitude,
                    "longitude": matched_location.longitude,
                }
                if matched_location
                else None,
                "road_segment": {
                    "id": matched_segment.id,
                    "code": matched_segment.code,
                    "name": matched_segment.name,
                    "road_type": matched_segment.road_type,
                    "length_km": matched_segment.length_km,
                    "lanes": matched_segment.lanes,
                    "capacity_veh_per_hr": matched_segment.capacity_veh_per_hr,
                    "speed_limit_kmph": matched_segment.speed_limit_kmph,
                    "junction_type": matched_segment.junction_type,
                    "lighting_quality": matched_segment.lighting_quality,
                    "road_surface_condition": matched_segment.road_surface_condition,
                    "geometry_coords": matched_segment.geometry_coords,
                    "data_source_type": matched_segment.data_source_type,
                    "source_name": matched_segment.source_name,
                },
                "current_traffic": {
                    "observed_at": latest_obs.observed_at if latest_obs else None,
                    "vehicle_count": latest_obs.vehicle_count if latest_obs else None,
                    "avg_speed_kmph": round(latest_obs.avg_speed_kmph, 1) if latest_obs else None,
                    "congestion_pct": round(latest_obs.congestion_pct, 1) if latest_obs else None,
                    "congestion_level": latest_obs.congestion_level if latest_obs else "Unavailable",
                    "weather_condition": latest_obs.weather_condition if latest_obs else "Unavailable",
                    "data_source_type": latest_obs.data_source_type if latest_obs else "SYNTHETIC_DEMO",
                    "source_name": latest_obs.source_name if latest_obs else "No observation recorded",
                },
                "historical_summary": {
                    "observation_count": agg["observation_count"] or 0,
                    "avg_congestion_pct": round(agg["avg_congestion"] or 0, 1),
                    "max_congestion_pct": round(agg["max_congestion"] or 0, 1),
                    "avg_speed_kmph": round(agg["avg_speed"] or 0, 1),
                    "avg_vehicle_volume": round(agg["avg_volume"] or 0),
                },
                "hourly_profile": hourly_profile,
                "daily_trend": daily_trend,
                "peak_hours": peak_hours,
                "congestion_prediction": cong_prediction,
                "accident_risk_prediction": risk_prediction,
                "accident_history": acc_summary,
                "nearby_hotspots": nearby_hotspots,
                "route_preview": alt_routes,
            }
        )
