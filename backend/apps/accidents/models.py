from django.db import models
from apps.geospatial.models import City, Location, RoadSegment, DATA_SOURCE_CHOICES


class AccidentRecord(models.Model):
    SEVERITY_CHOICES = [
        ("Minor", "Minor"),
        ("Moderate", "Moderate"),
        ("Severe", "Severe"),
        ("Fatal", "Fatal"),
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="accident_records")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.CASCADE, related_name="accident_records"
    )
    location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="accident_records"
    )
    occurred_at = models.DateTimeField(db_index=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, db_index=True)
    accident_type = models.CharField(max_length=80, default="Two-Wheeler Collision")
    vehicles_involved = models.PositiveSmallIntegerField(default=2)
    casualties = models.PositiveSmallIntegerField(default=0)
    injuries = models.PositiveSmallIntegerField(default=1)
    road_type = models.CharField(max_length=50, default="Arterial Road")
    road_condition = models.CharField(max_length=40, default="Dry")
    weather_condition = models.CharField(max_length=40, default="Clear")
    lighting_condition = models.CharField(max_length=40, default="Daylight")
    junction_type = models.CharField(max_length=60, default="Signalized Intersection")
    traffic_volume_at_time = models.PositiveIntegerField(default=1200)
    contributing_factor = models.CharField(max_length=120, default="Overspeeding / Signal Violation")
    is_sensitive = models.BooleanField(default=True)
    data_source_type = models.CharField(
        max_length=30, choices=DATA_SOURCE_CHOICES, default="SYNTHETIC_DEMO"
    )
    source_name = models.CharField(
        max_length=180, default="Vijayawada Road Safety Demonstration Dataset v1"
    )
    collection_date = models.DateField(null=True, blank=True)
    reliability_score = models.FloatField(default=0.75)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accident_records"
        ordering = ["-occurred_at"]
        indexes = [
            models.Index(fields=["city", "severity"]),
            models.Index(fields=["road_segment", "occurred_at"]),
            models.Index(fields=["city", "latitude", "longitude"], name="idx_acc_city_coords"),
        ]


class AccidentHotspot(models.Model):
    ALGORITHM_CHOICES = [("DBSCAN", "DBSCAN"), ("KMEANS", "K-Means")]
    RISK_CATEGORIES = [
        ("Low", "Low"),
        ("Moderate", "Moderate"),
        ("High", "High"),
        ("Critical", "Critical"),
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="accident_hotspots")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.SET_NULL, null=True, blank=True, related_name="hotspots"
    )
    name = models.CharField(max_length=160)
    algorithm = models.CharField(max_length=20, choices=ALGORITHM_CHOICES, default="DBSCAN")
    cluster_label = models.IntegerField(default=0)
    center_lat = models.FloatField()
    center_lng = models.FloatField()
    radius_meters = models.FloatField(default=350.0)
    accident_count = models.PositiveIntegerField(default=0)
    fatal_count = models.PositiveIntegerField(default=0)
    severe_count = models.PositiveIntegerField(default=0)
    risk_score = models.FloatField(default=0.0)
    risk_category = models.CharField(max_length=20, choices=RISK_CATEGORIES, default="High")
    dominant_accident_type = models.CharField(max_length=80, blank=True)
    polygon_geojson = models.JSONField(default=dict, blank=True)
    computed_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "accident_hotspots"
        ordering = ["-risk_score", "-accident_count"]
