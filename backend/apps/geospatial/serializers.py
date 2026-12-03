from rest_framework import serializers
from apps.geospatial.models import City, Location, RoadSegment, WeatherObservation


class CitySerializer(serializers.ModelSerializer):
    segment_count = serializers.IntegerField(source="road_segments.count", read_only=True)
    location_count = serializers.IntegerField(source="locations.count", read_only=True)

    class Meta:
        model = City
        fields = [
            "id",
            "name",
            "state",
            "country",
            "center_lat",
            "center_lng",
            "default_zoom",
            "boundary_geojson",
            "population_est",
            "is_primary",
            "is_active",
            "segment_count",
            "location_count",
        ]


class LocationSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)

    class Meta:
        model = Location
        fields = [
            "id",
            "city",
            "city_name",
            "name",
            "locality_type",
            "latitude",
            "longitude",
            "zone_name",
            "osm_id",
            "description",
            "is_popular_search",
        ]


class RoadSegmentSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    start_location_name = serializers.CharField(source="start_location.name", read_only=True)
    end_location_name = serializers.CharField(source="end_location.name", read_only=True)

    class Meta:
        model = RoadSegment
        fields = "__all__"


class WeatherObservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeatherObservation
        fields = "__all__"
