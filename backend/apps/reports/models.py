from django.db import models
from django.conf import settings
from apps.geospatial.models import City


class Report(models.Model):
    REPORT_TYPES = [
        ("city_traffic_summary", "City Traffic Summary"),
        ("congestion_analysis", "Congestion Analysis"),
        ("accident_analysis", "Accident Analysis"),
        ("accident_hotspot", "Accident Hotspot Report"),
        ("high_risk_road", "High-Risk Road Report"),
        ("peak_hour_forecast", "Peak-Hour Forecast"),
        ("ml_model_performance", "ML Model Performance Report"),
    ]
    FORMAT_CHOICES = [("pdf", "PDF"), ("csv", "CSV"), ("xlsx", "Excel")]

    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=40, choices=REPORT_TYPES, db_index=True)
    file_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default="pdf")
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True)
    filters_json = models.JSONField(default=dict)
    file_path = models.CharField(max_length=500, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reports_generated"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["report_type", "file_format", "-created_at"], name="idx_rep_type_fmt_dt"),
        ]
