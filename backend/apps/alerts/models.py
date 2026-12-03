from django.db import models
from django.conf import settings
from apps.geospatial.models import City, Location, RoadSegment


class TrafficAlert(models.Model):
    ALERT_TYPES = [
        ("high_congestion", "High Congestion Alert"),
        ("accident_hotspot", "Accident Hotspot Alert"),
        ("high_risk_road", "High-Risk Road Segment Alert"),
        ("weather_hazard", "Weather / Visibility Hazard"),
    ]
    SEVERITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="traffic_alerts")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.SET_NULL, null=True, blank=True, related_name="alerts"
    )
    location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="alerts"
    )
    alert_type = models.CharField(max_length=40, choices=ALERT_TYPES, db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="high")
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "alerts_traffic_alerts"
        ordering = ["-created_at"]


class Incident(models.Model):
    STATUS_CHOICES = [
        ("reported", "Reported"),
        ("acknowledged", "Acknowledged"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("dismissed", "Dismissed"),
    ]
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    INCIDENT_TYPES = [
        ("congestion_bottleneck", "Severe Congestion Bottleneck"),
        ("road_accident", "Road Accident"),
        ("road_closure", "Road Closure / Diversion"),
        ("signal_failure", "Traffic Signal Failure"),
        ("waterlogging", "Waterlogging / Surface Hazard"),
        ("breakdown", "Vehicle Breakdown"),
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="incidents")
    road_segment = models.ForeignKey(
        RoadSegment, on_delete=models.SET_NULL, null=True, blank=True, related_name="incidents"
    )
    location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="incidents"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    incident_type = models.CharField(max_length=40, choices=INCIDENT_TYPES, default="congestion_bottleneck")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="reported", db_index=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reported_incidents",
    )
    is_public_report = models.BooleanField(default=False)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_incidents",
    )
    operational_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "alerts_incidents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["city", "status", "priority"], name="idx_inc_city_stat_prio"),
            models.Index(fields=["assigned_to", "status"], name="idx_inc_officer_stat"),
        ]


class IncidentAssignment(models.Model):
    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="assignment_history"
    )
    officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="incident_assignments"
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="assignments_made"
    )
    notes = models.TextField(blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "alerts_incident_assignments"
        ordering = ["-assigned_at"]
