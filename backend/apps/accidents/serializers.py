from rest_framework import serializers
from apps.accidents.models import AccidentRecord, AccidentHotspot


class PublicAccidentSummarySerializer(serializers.ModelSerializer):
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)

    class Meta:
        model = AccidentRecord
        fields = [
            "id",
            "city",
            "road_segment",
            "road_segment_name",
            "location_name",
            "occurred_at",
            "latitude",
            "longitude",
            "severity",
            "accident_type",
            "road_type",
            "weather_condition",
            "data_source_type",
            "source_name",
        ]


class DetailedAccidentRecordSerializer(serializers.ModelSerializer):
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)
    road_segment_code = serializers.CharField(source="road_segment.code", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)

    class Meta:
        model = AccidentRecord
        fields = "__all__"


class AccidentHotspotSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    road_segment_name = serializers.CharField(source="road_segment.name", read_only=True)

    class Meta:
        model = AccidentHotspot
        fields = "__all__"
