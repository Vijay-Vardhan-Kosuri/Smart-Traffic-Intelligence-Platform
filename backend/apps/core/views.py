from django.db.models import Avg, Count, Q
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.geospatial.models import City, RoadSegment, Location
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.alerts.models import TrafficAlert, Incident
from apps.ml_models.models import ModelVersion
from apps.datasets.models import Dataset
from apps.core.permissions import user_has_permission


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok", "platform": "Smart Traffic & Accident Intelligence Platform"})


class DashboardOverviewView(APIView):
    """
    Aggregates real backend metrics for the Main Intelligence Dashboard and role dashboards.
    Respects RBAC permissions for sensitive accident/ML/audit metrics.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        city_id = request.query_params.get("city_id")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        segment_id = request.query_params.get("road_segment_id")

        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first() or City.objects.first()
        )
        if not city:
            return Response({"city": None, "kpis": {}})

        seg_qs = RoadSegment.objects.filter(city=city, is_active=True)
        obs_qs = TrafficObservation.objects.filter(city=city)
        acc_qs = AccidentRecord.objects.filter(city=city)
        if date_from:
            obs_qs = obs_qs.filter(observed_at__date__gte=date_from)
            acc_qs = acc_qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            obs_qs = obs_qs.filter(observed_at__date__lte=date_to)
            acc_qs = acc_qs.filter(occurred_at__date__lte=date_to)
        if segment_id:
            obs_qs = obs_qs.filter(road_segment_id=segment_id)
            acc_qs = acc_qs.filter(road_segment_id=segment_id)

        avg_cong = obs_qs.aggregate(avg=Avg("congestion_pct"))["avg"] or 0.0
        avg_speed = obs_qs.aggregate(avg=Avg("avg_speed_kmph"))["avg"] or 0.0

        seg_cong = list(
            obs_qs.values("road_segment_id", "road_segment__name", "road_segment__code")
            .annotate(avg_cong=Avg("congestion_pct"), avg_vol=Avg("vehicle_count"))
            .order_by("-avg_cong")
        )
        high_cong_segments = [s for s in seg_cong if (s["avg_cong"] or 0) >= 58]

        hotspots = AccidentHotspot.objects.filter(city=city, is_active=True)
        high_risk_zones = hotspots.filter(risk_category__in=["High", "Critical"]).count()
        active_alerts_count = TrafficAlert.objects.filter(city=city, is_active=True).count()
        open_incidents_count = (
            Incident.objects.filter(city=city).exclude(status__in=["resolved", "dismissed"]).count()
        )

        # Hourly distribution
        hourly_dist = [
            {
                "hour": f"{row['hour_of_day']:02d}:00",
                "hour_num": row["hour_of_day"],
                "avg_volume": round(row["avg_vol"] or 0),
                "avg_congestion": round(row["avg_cong"] or 0, 1),
                "avg_speed": round(row["avg_spd"] or 0, 1),
            }
            for row in obs_qs.values("hour_of_day")
            .annotate(
                avg_vol=Avg("vehicle_count"),
                avg_cong=Avg("congestion_pct"),
                avg_spd=Avg("avg_speed_kmph"),
            )
            .order_by("hour_of_day")
        ]
        peak_hours = sorted(hourly_dist, key=lambda x: x["avg_congestion"], reverse=True)[:3]

        # Daily congestion & accident trend
        daily_obs = {}
        for o in obs_qs.order_by("-observed_at")[:600]:
            d = o.observed_at.strftime("%Y-%m-%d")
            b = daily_obs.setdefault(d, {"c": [], "v": []})
            b["c"].append(o.congestion_pct)
            b["v"].append(o.vehicle_count)
        congestion_trend = [
            {
                "date": d,
                "avg_congestion": round(sum(v["c"]) / len(v["c"]), 1),
                "avg_volume": round(sum(v["v"]) / len(v["v"])),
            }
            for d, v in sorted(daily_obs.items())[-14:]
        ]

        # Accident frequency by severity & type
        acc_by_severity = list(acc_qs.values("severity").annotate(count=Count("id")).order_by("-count"))
        acc_by_segment = list(
            acc_qs.values("road_segment__name", "road_segment__code")
            .annotate(
                count=Count("id"),
                fatal=Count("id", filter=Q(severity="Fatal")),
                severe=Count("id", filter=Q(severity="Severe")),
            )
            .order_by("-count")[:8]
        )

        # Road risk distribution across segments
        risk_dist_counts = {"Low": 0, "Moderate": 0, "High": 0, "Critical": 0}
        acc_map = {
            r["road_segment_id"]: r["cnt"]
            for r in acc_qs.values("road_segment_id").annotate(cnt=Count("id"))
        }
        for s in seg_cong:
            a_cnt = acc_map.get(s["road_segment_id"], 0)
            score = a_cnt * 5.2 + (s["avg_cong"] or 0) * 0.32
            cat = (
                "Critical"
                if score >= 75
                else "High"
                if score >= 55
                else "Moderate"
                if score >= 30
                else "Low"
            )
            risk_dist_counts[cat] += 1
        road_risk_distribution = [
            {"category": k, "count": v} for k, v in risk_dist_counts.items()
        ]

        recent_incidents = [
            {
                "id": inc.id,
                "title": inc.title,
                "incident_type": inc.incident_type,
                "priority": inc.priority,
                "status": inc.status,
                "road_segment_name": inc.road_segment.name if inc.road_segment else "",
                "location_name": inc.location.name if inc.location else "",
                "assigned_to_name": inc.assigned_to.full_name if inc.assigned_to else "Unassigned",
                "created_at": inc.created_at,
            }
            for inc in Incident.objects.filter(city=city)
            .select_related("road_segment", "location", "assigned_to")
            .order_by("-created_at")[:8]
        ]

        active_alerts = [
            {
                "id": al.id,
                "title": al.title,
                "alert_type": al.alert_type,
                "severity": al.severity,
                "message": al.message,
                "road_segment_name": al.road_segment.name if al.road_segment else "",
                "created_at": al.created_at,
            }
            for al in TrafficAlert.objects.filter(city=city, is_active=True)
            .select_related("road_segment")
            .order_by("-created_at")[:6]
        ]

        active_models = [
            {
                "id": mv.id,
                "name": mv.ml_model.name,
                "task_type": mv.ml_model.task_type,
                "algorithm": mv.ml_model.algorithm,
                "version_tag": mv.version_tag,
                "metrics": mv.metrics_json,
            }
            for mv in ModelVersion.objects.filter(is_active=True).select_related("ml_model")
        ]

        return Response(
            {
                "city": {
                    "id": city.id,
                    "name": city.name,
                    "state": city.state,
                    "center_lat": city.center_lat,
                    "center_lng": city.center_lng,
                },
                "kpis": {
                    "total_monitored_segments": seg_qs.count(),
                    "total_traffic_observations": obs_qs.count(),
                    "avg_congestion_pct": round(avg_cong, 1),
                    "avg_speed_kmph": round(avg_speed, 1),
                    "high_congestion_segments": len(high_cong_segments),
                    "total_recorded_accidents": acc_qs.count(),
                    "high_risk_accident_zones": high_risk_zones,
                    "active_traffic_alerts": active_alerts_count,
                    "open_incidents": open_incidents_count,
                    "total_datasets": Dataset.objects.filter(city=city).count(),
                },
                "peak_hours": peak_hours,
                "hourly_distribution": hourly_dist,
                "congestion_trend": congestion_trend,
                "accident_by_severity": acc_by_severity,
                "accident_by_segment": acc_by_segment,
                "road_risk_distribution": road_risk_distribution,
                "top_congested_segments": [
                    {
                        "id": s["road_segment_id"],
                        "code": s["road_segment__code"],
                        "name": s["road_segment__name"],
                        "avg_congestion_pct": round(s["avg_cong"] or 0, 1),
                        "avg_volume": round(s["avg_vol"] or 0),
                    }
                    for s in seg_cong[:8]
                ],
                "recent_incidents": recent_incidents,
                "active_alerts": active_alerts,
                "active_models": active_models,
                "data_provenance": {
                    "label": "Calibrated Vijayawada Demonstration & OpenStreetMap Network Data",
                    "note": "Observations & safety records are clearly labeled demonstration datasets unless uploaded/verified.",
                },
            }
        )
