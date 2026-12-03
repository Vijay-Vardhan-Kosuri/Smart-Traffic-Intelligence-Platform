from rest_framework import serializers
from apps.alerts.models import TrafficAlert, Incident, IncidentAssignment


class TrafficAlertSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)

    class Meta:
        model = TrafficAlert
        fields = "__all__"


class IncidentAssignmentSerializer(serializers.ModelSerializer):
    officer_name = serializers.CharField(source="officer.full_name", read_only=True)
    assigned_by_name = serializers.CharField(source="assigned_by.username", read_only=True)

    class Meta:
        model = IncidentAssignment
        fields = "__all__"


class IncidentSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)
    reported_by_name = serializers.CharField(source="reported_by.username", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True)
    assignment_history = IncidentAssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = Incident
        fields = "__all__"
