from django.db import models
from django.conf import settings
from apps.geospatial.models import City, Location


class RouteRecommendation(models.Model):
    CRITERIA_CHOICES = [
        ("balanced", "Balanced (Time + Safety)"),
        ("fastest", "Minimum Estimated Travel Time"),
        ("lowest_congestion", "Lowest Predicted Congestion"),
        ("safest", "Lowest Accident-Risk Exposure"),
    ]
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="route_recommendations")
    origin_location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name="origin_routes"
    )
    destination_location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name="destination_routes"
    )
    criteria = models.CharField(max_length=30, choices=CRITERIA_CHOICES, default="balanced")
    primary_route_json = models.JSONField(default=dict)
    alternative_routes_json = models.JSONField(default=list)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "routing_recommendations"
        ordering = ["-created_at"]
