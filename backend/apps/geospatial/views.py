from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Avg, Count

from apps.geospatial.models import City, Location, RoadSegment, WeatherObservation
from apps.geospatial.serializers import (
    CitySerializer,
    LocationSerializer,
    RoadSegmentSerializer,
    WeatherObservationSerializer,
)
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.alerts.models import Incident, TrafficAlert
from apps.predictions.models import TrafficPrediction, AccidentRiskPrediction
from apps.core.permissions import HasPlatformPermission
from apps.audit.services import log_audit_event


class CityViewSet(viewsets.ModelViewSet):
    queryset = City.objects.all()
    serializer_class = CitySerializer
    pagination_class = None

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), HasPlatformPermission()]

    required_permission = "cities.manage"

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit_event(
            action_type="CITY_CREATED",
            module="geospatial",
            description=f"Added city configuration: {obj.name}, {obj.state}.",
            actor=self.request.user,
            request=self.request,
            target_type="City",
            target_id=obj.id,
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit_event(
            action_type="CITY_UPDATED",
            module="geospatial",
            description=f"Updated city boundary/configuration: {obj.name}.",
            actor=self.request.user,
            request=self.request,
            target_type="City",
            target_id=obj.id,
        )


class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.select_related("city").all()
    serializer_class = LocationSerializer
    pagination_class = None
    filterset_fields = ["city", "locality_type", "zone_name", "is_popular_search"]
    search_fields = ["name", "zone_name", "description"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), HasPlatformPermission()]

    required_permission = "cities.manage"


class RoadSegmentViewSet(viewsets.ModelViewSet):
    queryset = RoadSegment.objects.select_related("city", "start_location", "end_location").all()
    serializer_class = RoadSegmentSerializer
    pagination_class = None
    filterset_fields = ["city", "road_type", "zone_name", "is_active"]
    search_fields = ["code", "name", "zone_name"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), HasPlatformPermission()]

    required_permission = "cities.manage"


class WeatherObservationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WeatherObservation.objects.select_related("city").all()
    serializer_class = WeatherObservationSerializer
    permission_classes = [AllowAny]
    filterset_fields = ["city", "condition"]


class MapLayersView(APIView):
    """
    Returns unified geospatial GeoJSON/feature layers for the Interactive City Map:
    - traffic congestion layer
    - accident hotspot layer
    - high-risk road segment layer
    - active traffic incidents layer
    - predicted congestion layer
    """

    permission_classes = [AllowAny]

    def get(self, request):
        city_id = request.query_params.get("city_id")
        risk_filter = request.query_params.get("risk_category")
        severity_filter = request.query_params.get("severity")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first() or City.objects.first()
        )
        if not city:
            return Response({"city": None, "segments": [], "hotspots": [], "incidents": [], "accidents": []})

        segments_qs = RoadSegment.objects.filter(city=city, is_active=True)
        obs_stats = (
            TrafficObservation.objects.filter(city=city)
            .values("road_segment_id")
            .annotate(
                avg_congestion=Avg("congestion_pct"),
                avg_speed=Avg("avg_speed_kmph"),
                avg_volume=Avg("vehicle_count"),
            )
        )
        obs_map = {row["road_segment_id"]: row for row in obs_stats}

        acc_qs = AccidentRecord.objects.filter(city=city)
        if severity_filter:
            acc_qs = acc_qs.filter(severity=severity_filter)
        if date_from:
            acc_qs = acc_qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            acc_qs = acc_qs.filter(occurred_at__date__lte=date_to)

        acc_counts = (
            acc_qs.values("road_segment_id")
            .annotate(total_accidents=Count("id"))
        )
        acc_map = {row["road_segment_id"]: row["total_accidents"] for row in acc_counts}

        latest_preds = {}
        for pred in TrafficPrediction.objects.filter(city=city).order_by("-created_at")[:100]:
            if pred.road_segment_id not in latest_preds:
                latest_preds[pred.road_segment_id] = pred

        latest_risks = {}
        for risk in AccidentRiskPrediction.objects.filter(city=city).order_by("-created_at")[:100]:
            if risk.road_segment_id not in latest_risks:
                latest_risks[risk.road_segment_id] = risk

        segment_features = []
        for seg in segments_qs:
            stat = obs_map.get(seg.id, {})
            avg_cong = round(float(stat.get("avg_congestion") or 42.0), 1)
            avg_spd = round(float(stat.get("avg_speed") or seg.speed_limit_kmph * 0.7), 1)
            avg_vol = round(float(stat.get("avg_volume") or seg.capacity_veh_per_hr * 0.45))
            acc_total = acc_map.get(seg.id, 0)

            cong_cat = (
                "Severe"
                if avg_cong >= 78
                else "High"
                if avg_cong >= 58
                else "Moderate"
                if avg_cong >= 35
                else "Low"
            )
            risk_obj = latest_risks.get(seg.id)
            if risk_obj:
                risk_cat = risk_obj.risk_category
                risk_score = round(risk_obj.risk_score, 1)
            else:
                risk_score = min(98.0, round(acc_total * 5.2 + avg_cong * 0.32, 1))
                risk_cat = (
                    "Critical"
                    if risk_score >= 75
                    else "High"
                    if risk_score >= 55
                    else "Moderate"
                    if risk_score >= 30
                    else "Low"
                )

            if risk_filter and risk_cat.lower() != risk_filter.lower():
                continue

            pred_obj = latest_preds.get(seg.id)
            segment_features.append(
                {
                    "id": seg.id,
                    "code": seg.code,
                    "name": seg.name,
                    "road_type": seg.road_type,
                    "zone_name": seg.zone_name,
                    "length_km": seg.length_km,
                    "lanes": seg.lanes,
                    "speed_limit_kmph": seg.speed_limit_kmph,
                    "geometry_coords": seg.geometry_coords,
                    "avg_congestion_pct": avg_cong,
                    "congestion_category": cong_cat,
                    "avg_speed_kmph": avg_spd,
                    "avg_volume": avg_vol,
                    "accident_count": acc_total,
                    "risk_score": risk_score,
                    "risk_category": risk_cat,
                    "predicted_congestion_pct": round(pred_obj.congestion_pct, 1) if pred_obj else None,
                    "predicted_category": pred_obj.congestion_category if pred_obj else None,
                    "data_source_type": seg.data_source_type,
                }
            )

        hotspots_qs = AccidentHotspot.objects.filter(city=city, is_active=True)
        if risk_filter:
            hotspots_qs = hotspots_qs.filter(risk_category__iexact=risk_filter)

        hotspots = [
            {
                "id": h.id,
                "name": h.name,
                "algorithm": h.algorithm,
                "center_lat": h.center_lat,
                "center_lng": h.center_lng,
                "radius_meters": h.radius_meters,
                "accident_count": h.accident_count,
                "fatal_count": h.fatal_count,
                "severe_count": h.severe_count,
                "risk_score": h.risk_score,
                "risk_category": h.risk_category,
                "dominant_accident_type": h.dominant_accident_type,
                "polygon_geojson": h.polygon_geojson,
            }
            for h in hotspots_qs
        ]

        incidents = [
            {
                "id": inc.id,
                "title": inc.title,
                "incident_type": inc.incident_type,
                "priority": inc.priority,
                "status": inc.status,
                "latitude": inc.latitude,
                "longitude": inc.longitude,
                "road_segment_name": inc.road_segment.name if inc.road_segment else "",
                "created_at": inc.created_at,
            }
            for inc in Incident.objects.filter(city=city).exclude(status__in=["resolved", "dismissed"])[:50]
            if inc.latitude and inc.longitude
        ]

        # Public users receive non-sensitive coordinates/severity summary only
        acc_points = [
            {
                "id": a.id,
                "latitude": a.latitude,
                "longitude": a.longitude,
                "severity": a.severity,
                "accident_type": a.accident_type,
                "occurred_at": a.occurred_at,
                "road_segment_name": a.road_segment.name if a.road_segment else "",
                "data_source_type": a.data_source_type,
            }
            for a in acc_qs[:300]
        ]

        locations = LocationSerializer(Location.objects.filter(city=city), many=True).data

        return Response(
            {
                "city": CitySerializer(city).data,
                "locations": locations,
                "segments": segment_features,
                "hotspots": hotspots,
                "incidents": incidents,
                "accidents": acc_points,
                "provenance_note": "Road geometry sourced from OpenStreetMap Vijayawada; historical observations & safety records labeled per dataset source metadata.",
            }
        )
