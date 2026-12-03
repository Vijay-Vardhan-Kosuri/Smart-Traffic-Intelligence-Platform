from django.db.models import Count, Sum
from django.db.models.functions import ExtractHour
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.accidents.serializers import (
    PublicAccidentSummarySerializer,
    DetailedAccidentRecordSerializer,
    AccidentHotspotSerializer,
)
from apps.accidents.clustering import detect_accident_hotspots
from apps.geospatial.models import City
from apps.core.permissions import HasPlatformPermission, user_has_permission
from apps.audit.services import log_audit_event


class AccidentRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AccidentRecord.objects.select_related(
        "city", "road_segment", "location"
    ).all()
    permission_classes = [IsAuthenticated]
    filterset_fields = [
        "city",
        "road_segment",
        "severity",
        "accident_type",
        "road_type",
        "weather_condition",
        "lighting_condition",
        "data_source_type",
    ]
    search_fields = ["road_segment__name", "location__name", "accident_type"]

    def get_serializer_class(self):
        if user_has_permission(self.request.user, "accidents.view_detailed"):
            return DetailedAccidentRecordSerializer
        return PublicAccidentSummarySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        if date_from:
            qs = qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(occurred_at__date__lte=date_to)
        return qs


class AccidentHotspotViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AccidentHotspot.objects.select_related("city", "road_segment").filter(is_active=True)
    serializer_class = AccidentHotspotSerializer
    permission_classes = [AllowAny]
    pagination_class = None
    filterset_fields = ["city", "algorithm", "risk_category"]

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[IsAuthenticated, HasPlatformPermission],
    )
    def run_clustering(self, request):
        if not user_has_permission(request.user, "accidents.analyze"):
            return Response(
                {"message": "Requires Road Safety Analyst, Data Scientist, or Super Admin role."},
                status=403,
            )
        city_id = request.data.get("city_id")
        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first()
        )
        if not city:
            return Response({"message": "City not found."}, status=404)

        algorithm = request.data.get("algorithm", "DBSCAN")
        eps_km = float(request.data.get("eps_km", 0.45))
        min_samples = int(request.data.get("min_samples", 3))
        n_clusters = int(request.data.get("n_clusters", 6))
        severity_filter = request.data.get("severity", "")

        hotspots = detect_accident_hotspots(
            city=city,
            algorithm=algorithm,
            eps_km=eps_km,
            min_samples=min_samples,
            n_clusters=n_clusters,
            severity_filter=severity_filter,
        )
        log_audit_event(
            action_type="HOTSPOT_CLUSTERING_EXECUTED",
            module="accidents",
            description=f"Executed {algorithm} hotspot clustering for {city.name}; detected {len(hotspots)} clusters.",
            actor=request.user,
            request=request,
            target_type="City",
            target_id=city.id,
        )
        return Response(
            {
                "algorithm": algorithm,
                "cluster_count": len(hotspots),
                "hotspots": AccidentHotspotSerializer(hotspots, many=True).data,
            }
        )


class AccidentAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        city_id = request.query_params.get("city_id")
        severity = request.query_params.get("severity")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        qs = AccidentRecord.objects.select_related("road_segment", "location")
        if city_id:
            qs = qs.filter(city_id=city_id)
        if severity:
            qs = qs.filter(severity=severity)
        if date_from:
            qs = qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(occurred_at__date__lte=date_to)

        total = qs.count()
        by_severity = list(qs.values("severity").annotate(count=Count("id")).order_by("-count"))
        by_type = list(qs.values("accident_type").annotate(count=Count("id")).order_by("-count"))
        by_weather = list(qs.values("weather_condition").annotate(count=Count("id")).order_by("-count"))
        by_lighting = list(qs.values("lighting_condition").annotate(count=Count("id")).order_by("-count"))
        by_hour = [
            {"hour": f"{row['hour']:02d}:00", "count": row["count"]}
            for row in qs.annotate(hour=ExtractHour("occurred_at"))
            .values("hour")
            .annotate(count=Count("id"))
            .order_by("hour")
        ]
        top_segments = list(
            qs.values("road_segment_id", "road_segment__name", "road_segment__code")
            .annotate(
                accident_count=Count("id"),
                fatal_count=Count("id", filter=models_Q_fatal()),
                total_injuries=Sum("injuries"),
            )
            .order_by("-accident_count")[:10]
        )

        can_view_detailed = user_has_permission(request.user, "accidents.view_detailed")
        if not can_view_detailed:
            for seg in top_segments:
                seg.pop("total_injuries", None)

        return Response(
            {
                "total_accidents": total,
                "by_severity": by_severity,
                "by_type": by_type,
                "by_weather": by_weather,
                "by_lighting": by_lighting,
                "by_hour": by_hour,
                "high_risk_segments": top_segments,
                "can_view_sensitive_details": can_view_detailed,
            }
        )


def models_Q_fatal():
    from django.db.models import Q
    return Q(severity="Fatal")
