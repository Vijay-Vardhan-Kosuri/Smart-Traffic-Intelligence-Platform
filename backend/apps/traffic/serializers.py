from rest_framework import serializers
from apps.traffic.models import TrafficObservation


class TrafficObservationSerializer(serializers.ModelSerializer):
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)
    road_segment_code = serializers.CharField(source="road_segment.code", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)

    class Meta:
        model = TrafficObservation
        fields = "__all__"
