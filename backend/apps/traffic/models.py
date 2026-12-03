from django.db import models
from apps.geospatial.models import City, Location, RoadSegment, DATA_SOURCE_CHOICES


class TrafficObservation(models.Model):
    CONGESTION_LEVELS = [
        ("Low", "Low"),
        ("Moderate", "Moderate"),
        ("High", "High"),
        ("Severe", "Severe"),
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="traffic_observations")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.CASCADE, related_name="traffic_observations"
    )
    location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="traffic_observations"
    )
    observed_at = models.DateTimeField(db_index=True)
    hour_of_day = models.PositiveSmallIntegerField(db_index=True)
    day_of_week = models.PositiveSmallIntegerField(db_index=True)  # 0=Mon..6=Sun
    is_weekend = models.BooleanField(default=False, db_index=True)
    is_holiday = models.BooleanField(default=False)
    vehicle_count = models.PositiveIntegerField()
    two_wheeler_count = models.PositiveIntegerField(default=0)
    four_wheeler_count = models.PositiveIntegerField(default=0)
    heavy_vehicle_count = models.PositiveIntegerField(default=0)
    avg_speed_kmph = models.FloatField()
    congestion_pct = models.FloatField(db_index=True)
    congestion_level = models.CharField(
        max_length=20, choices=CONGESTION_LEVELS, db_index=True
    )
    weather_condition = models.CharField(max_length=50, default="Clear")
    data_source_type = models.CharField(
        max_length=30, choices=DATA_SOURCE_CHOICES, default="SYNTHETIC_DEMO"
    )
    source_name = models.CharField(
        max_length=180, default="Vijayawada Calibrated Demonstration Traffic Dataset v1"
    )
    collection_date = models.DateField(null=True, blank=True)
    geographical_coverage = models.CharField(
        max_length=180, default="Vijayawada Municipal Corporation Road Network"
    )
    reliability_score = models.FloatField(default=0.72)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "traffic_observations"
        ordering = ["-observed_at"]
        indexes = [
            models.Index(fields=["road_segment", "observed_at"]),
            models.Index(fields=["city", "congestion_level"]),
            models.Index(fields=["city", "hour_of_day", "is_weekend"], name="idx_traf_city_hr_wknd"),
        ]
