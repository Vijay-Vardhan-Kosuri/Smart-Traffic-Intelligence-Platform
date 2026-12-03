from django.db import models
from django.conf import settings
from apps.geospatial.models import City, RoadSegment
from apps.ml_models.models import ModelVersion


class TrafficPrediction(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="traffic_predictions")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.CASCADE, related_name="traffic_predictions"
    )
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    target_datetime = models.DateTimeField(db_index=True)
    expected_volume = models.PositiveIntegerField()
    expected_speed_kmph = models.FloatField()
    congestion_pct = models.FloatField()
    congestion_category = models.CharField(max_length=20)
    weather_condition = models.CharField(max_length=50, default="Clear")
    is_holiday = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pred_traffic_predictions"
        ordering = ["-created_at"]


class AccidentRiskPrediction(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="accident_risk_predictions")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.CASCADE, related_name="accident_risk_predictions"
    )
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    target_datetime = models.DateTimeField(db_index=True)
    risk_score = models.FloatField()
    risk_category = models.CharField(max_length=20)
    accident_probability = models.FloatField()
    contributing_factors_json = models.JSONField(default=list)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pred_accident_risk_predictions"
        ordering = ["-created_at"]


class PeakTrafficForecast(models.Model):
    HORIZON_CHOICES = [
        ("hourly", "Hourly"),
        ("daily", "Daily"),
        ("weekly", "Weekly"),
    ]
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="peak_forecasts")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.CASCADE, related_name="peak_forecasts"
    )
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    horizon_type = models.CharField(max_length=20, choices=HORIZON_CHOICES, default="hourly")
    forecast_timestamp = models.DateTimeField(db_index=True)
    predicted_volume = models.FloatField()
    lower_ci = models.FloatField()
    upper_ci = models.FloatField()
    is_peak_hour = models.BooleanField(default=False)
    weekday_type = models.CharField(max_length=20, default="Weekday")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pred_peak_forecasts"
        ordering = ["forecast_timestamp"]
        indexes = [
            models.Index(fields=["city", "horizon_type", "forecast_timestamp"], name="idx_fc_city_hor_ts"),
        ]
