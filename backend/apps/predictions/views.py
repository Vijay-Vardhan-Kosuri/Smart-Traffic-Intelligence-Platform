import os
from datetime import datetime, timedelta
import joblib
import numpy as np
import pandas as pd
from django.db.models import Avg
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.geospatial.models import City, RoadSegment
from apps.traffic.models import TrafficObservation
from apps.ml_models.models import ModelVersion
from apps.ml_models.pipeline import (
    predict_congestion_for_segment,
    predict_accident_risk_for_segment,
)
from apps.predictions.models import (
    TrafficPrediction,
    AccidentRiskPrediction,
)
from apps.core.permissions import HasPlatformPermission


class CongestionPredictView(APIView):
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "traffic.predict"

    def post(self, request):
        segment_id = request.data.get("road_segment_id")
        target_str = request.data.get("target_datetime")
        weather = request.data.get("weather_condition", "Clear")
        is_holiday = bool(request.data.get("is_holiday", False))
        model_version_id = request.data.get("model_version_id")

        seg = RoadSegment.objects.select_related("city").filter(id=segment_id).first()
        if not seg:
            return Response({"message": "Valid road_segment_id is required."}, status=400)

        try:
            target_dt = (
                datetime.fromisoformat(target_str.replace("Z", "+00:00"))
                if target_str
                else timezone.localtime(timezone.now())
            )
            if timezone.is_naive(target_dt):
                target_dt = timezone.make_aware(target_dt, timezone.get_current_timezone())
        except Exception:
            return Response({"message": "Invalid target_datetime format."}, status=400)

        mv = (
            ModelVersion.objects.filter(id=model_version_id).select_related("ml_model").first()
            if model_version_id
            else None
        )
        res = predict_congestion_for_segment(
            road_segment=seg,
            target_dt=target_dt,
            weather_condition=weather,
            is_holiday=is_holiday,
            model_version=mv,
            user=request.user,
            log_prediction=True,
        )
        if not res.get("model_available"):
            return Response(res, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        used_mv = mv or ModelVersion.objects.filter(
            ml_model__task_type="congestion_regression", is_active=True
        ).first()
        TrafficPrediction.objects.create(
            city=seg.city,
            road_segment=seg,
            model_version=used_mv,
            target_datetime=target_dt,
            expected_volume=res["expected_volume"],
            expected_speed_kmph=res["expected_speed_kmph"],
            congestion_pct=res["congestion_pct"],
            congestion_category=res["congestion_category"],
            weather_condition=weather,
            is_holiday=is_holiday,
            created_by=request.user,
        )

        # Build 24-hour predicted curve for the selected date & segment
        base_day = target_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        hourly_curve = []
        for h in range(24):
            dt_h = base_day + timedelta(hours=h)
            p_h = predict_congestion_for_segment(
                road_segment=seg,
                target_dt=dt_h,
                weather_condition=weather,
                is_holiday=is_holiday,
                model_version=used_mv,
            )
            hourly_curve.append(
                {
                    "hour": f"{h:02d}:00",
                    "congestion_pct": p_h.get("congestion_pct", 0),
                    "expected_volume": p_h.get("expected_volume", 0),
                    "expected_speed_kmph": p_h.get("expected_speed_kmph", 0),
                    "category": p_h.get("congestion_category", "Low"),
                }
            )
        res["hourly_curve"] = hourly_curve
        return Response(res)


class AccidentRiskPredictView(APIView):
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "accidents.predict"

    def post(self, request):
        segment_id = request.data.get("road_segment_id")
        target_str = request.data.get("target_datetime")
        weather = request.data.get("weather_condition", "Clear")
        traffic_volume = request.data.get("traffic_volume")
        model_version_id = request.data.get("model_version_id")

        seg = RoadSegment.objects.select_related("city").filter(id=segment_id).first()
        if not seg:
            return Response({"message": "Valid road_segment_id is required."}, status=400)

        try:
            target_dt = (
                datetime.fromisoformat(target_str.replace("Z", "+00:00"))
                if target_str
                else timezone.localtime(timezone.now())
            )
            if timezone.is_naive(target_dt):
                target_dt = timezone.make_aware(target_dt, timezone.get_current_timezone())
        except Exception:
            return Response({"message": "Invalid target_datetime format."}, status=400)

        mv = (
            ModelVersion.objects.filter(id=model_version_id).select_related("ml_model").first()
            if model_version_id
            else None
        )
        res = predict_accident_risk_for_segment(
            road_segment=seg,
            target_dt=target_dt,
            weather_condition=weather,
            traffic_volume=int(traffic_volume) if traffic_volume else None,
            model_version=mv,
            user=request.user,
            log_prediction=True,
        )
        if not res.get("model_available"):
            return Response(res, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        used_mv = mv or ModelVersion.objects.filter(
            ml_model__task_type="accident_classification", is_active=True
        ).first()
        AccidentRiskPrediction.objects.create(
            city=seg.city,
            road_segment=seg,
            model_version=used_mv,
            target_datetime=target_dt,
            risk_score=res["risk_score"],
            risk_category=res["risk_category"],
            accident_probability=res["accident_probability"],
            contributing_factors_json=res["contributing_factors"],
            created_by=request.user,
        )

        # Evaluate all segments in the city for comparative risk table
        corridor_ranking = []
        for s in RoadSegment.objects.filter(city=seg.city, is_active=True):
            r = predict_accident_risk_for_segment(
                road_segment=s,
                target_dt=target_dt,
                weather_condition=weather,
                model_version=used_mv,
            )
            if r.get("model_available"):
                corridor_ranking.append(
                    {
                        "road_segment_id": s.id,
                        "code": s.code,
                        "name": s.name,
                        "road_type": s.road_type,
                        "risk_score": r["risk_score"],
                        "risk_category": r["risk_category"],
                        "accident_probability": r["accident_probability"],
                    }
                )
        corridor_ranking.sort(key=lambda x: x["risk_score"], reverse=True)
        res["corridor_risk_ranking"] = corridor_ranking
        return Response(res)


class PeakForecastView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        city_id = request.query_params.get("city_id")
        segment_id = request.query_params.get("road_segment_id")
        horizon = request.query_params.get("horizon", "hourly")  # hourly, daily, weekly

        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first()
        )
        if not city:
            return Response({"model_available": False, "message": "City not found."}, status=404)

        mv = (
            ModelVersion.objects.filter(
                ml_model__task_type="peak_forecasting",
                is_active=True,
                approval_status="approved",
            )
            .select_related("ml_model")
            .first()
        )

        obs_qs = TrafficObservation.objects.filter(city=city)
        if segment_id:
            obs_qs = obs_qs.filter(road_segment_id=segment_id)

        # Weekday vs weekend comparison
        weekday_hourly = (
            obs_qs.filter(is_weekend=False)
            .values("hour_of_day")
            .annotate(avg_volume=Avg("vehicle_count"), avg_cong=Avg("congestion_pct"))
            .order_by("hour_of_day")
        )
        weekend_hourly = (
            obs_qs.filter(is_weekend=True)
            .values("hour_of_day")
            .annotate(avg_volume=Avg("vehicle_count"), avg_cong=Avg("congestion_pct"))
            .order_by("hour_of_day")
        )
        wd_map = {r["hour_of_day"]: r for r in weekday_hourly}
        we_map = {r["hour_of_day"]: r for r in weekend_hourly}
        weekday_vs_weekend = [
            {
                "hour": f"{h:02d}:00",
                "weekday_volume": round(wd_map.get(h, {}).get("avg_volume") or 0),
                "weekend_volume": round(we_map.get(h, {}).get("avg_volume") or 0),
                "weekday_congestion": round(wd_map.get(h, {}).get("avg_cong") or 0, 1),
                "weekend_congestion": round(we_map.get(h, {}).get("avg_cong") or 0, 1),
            }
            for h in range(24)
        ]

        # Holiday vs regular day comparison
        holiday_avg = obs_qs.filter(is_holiday=True).aggregate(v=Avg("vehicle_count"), c=Avg("congestion_pct"))
        regular_avg = obs_qs.filter(is_holiday=False).aggregate(v=Avg("vehicle_count"), c=Avg("congestion_pct"))

        if not mv or not mv.artifact_path or not os.path.exists(mv.artifact_path):
            return Response(
                {
                    "model_available": False,
                    "message": "No active Peak Traffic Forecasting model is deployed yet.",
                    "weekday_vs_weekend": weekday_vs_weekend,
                },
                status=status.HTTP_200_OK,
            )

        bundle = joblib.load(mv.artifact_path)
        hw_model = bundle["model"]
        resid_std = max(60.0, float(bundle.get("resid_std", 120.0)))

        # Scale factor if filtering by single road segment vs city-wide hourly average
        city_avg = TrafficObservation.objects.filter(city=city).aggregate(v=Avg("vehicle_count"))["v"] or 1500.0
        seg_avg = obs_qs.aggregate(v=Avg("vehicle_count"))["v"] or city_avg
        scale = float(seg_avg / max(1.0, city_avg))

        steps = 24 if horizon == "hourly" else (7 * 24 if horizon == "daily" else 14 * 24)
        raw_fc = hw_model.forecast(steps)
        last_obs = obs_qs.order_by("-observed_at").first()
        start_ts = (
            timezone.localtime(last_obs.observed_at)
            if last_obs
            else timezone.localtime(timezone.now())
        )

        # Recent 24h historical points for overlay
        recent_hist_rows = list(
            obs_qs.values("hour_of_day")
            .annotate(avg_volume=Avg("vehicle_count"))
            .order_by("hour_of_day")
        )
        hist_by_hour = {r["hour_of_day"]: round(r["avg_volume"] or 0) for r in recent_hist_rows}

        forecast_series = []
        for i, val in enumerate(raw_fc):
            ts = start_ts + timedelta(hours=i + 1)
            pred_v = max(120.0, float(val) * scale)
            margin = 1.96 * resid_std * scale * (1 + 0.015 * min(i, 48))
            forecast_series.append(
                {
                    "timestamp": ts.isoformat(),
                    "label": ts.strftime("%a %H:00") if horizon != "hourly" else ts.strftime("%H:00"),
                    "hour_of_day": ts.hour,
                    "historical_baseline": hist_by_hour.get(ts.hour),
                    "predicted_volume": round(pred_v),
                    "lower_ci": round(max(60.0, pred_v - margin)),
                    "upper_ci": round(pred_v + margin),
                    "is_peak_hour": ts.hour in (8, 9, 10, 17, 18, 19, 20),
                }
            )

        if horizon == "daily":
            daily_agg = {}
            for item in forecast_series:
                day_key = item["timestamp"][:10]
                b = daily_agg.setdefault(day_key, {"p": [], "l": [], "u": []})
                b["p"].append(item["predicted_volume"])
                b["l"].append(item["lower_ci"])
                b["u"].append(item["upper_ci"])
            forecast_series = [
                {
                    "label": d,
                    "predicted_volume": round(sum(v["p"]) / len(v["p"])),
                    "lower_ci": round(sum(v["l"]) / len(v["l"])),
                    "upper_ci": round(sum(v["u"]) / len(v["u"])),
                    "is_peak_hour": False,
                }
                for d, v in daily_agg.items()
            ]
        elif horizon == "weekly":
            weekly_agg = {"Week 1": {"p": [], "l": [], "u": []}, "Week 2": {"p": [], "l": [], "u": []}}
            for idx, item in enumerate(forecast_series):
                wk = "Week 1" if idx < 168 else "Week 2"
                weekly_agg[wk]["p"].append(item["predicted_volume"])
                weekly_agg[wk]["l"].append(item["lower_ci"])
                weekly_agg[wk]["u"].append(item["upper_ci"])
            forecast_series = [
                {
                    "label": wk,
                    "predicted_volume": round(sum(v["p"]) / max(1, len(v["p"]))),
                    "lower_ci": round(sum(v["l"]) / max(1, len(v["l"]))),
                    "upper_ci": round(sum(v["u"]) / max(1, len(v["u"]))),
                }
                for wk, v in weekly_agg.items()
            ]

        peak_hours = sorted(
            weekday_vs_weekend, key=lambda x: x["weekday_volume"], reverse=True
        )[:4]

        return Response(
            {
                "model_available": True,
                "model_name": mv.ml_model.name,
                "model_version": mv.version_tag,
                "metrics": mv.metrics_json,
                "horizon": horizon,
                "forecast": forecast_series,
                "weekday_vs_weekend": weekday_vs_weekend,
                "peak_hours": peak_hours,
                "holiday_comparison": {
                    "holiday_avg_volume": round(holiday_avg["v"] or 0),
                    "holiday_avg_congestion": round(holiday_avg["c"] or 0, 1),
                    "regular_avg_volume": round(regular_avg["v"] or 0),
                    "regular_avg_congestion": round(regular_avg["c"] or 0, 1),
                },
            }
        )
