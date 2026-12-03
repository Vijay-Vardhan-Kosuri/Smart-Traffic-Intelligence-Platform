"""Unit tests for Vijayawada bounds, GeoJSON FeatureCollection, and weather impact."""
from django.test import SimpleTestCase
from apps.geospatial.bounds import is_within_vijayawada_bbox, get_city_center
from apps.geospatial.geojson_utils import segments_to_feature_collection
from apps.geospatial.weather_impact import adjust_speed_for_weather


class GeoAnalyticsUnitTests(SimpleTestCase):
    def test_vijayawada_bounds_and_geojson(self):
        self.assertTrue(is_within_vijayawada_bbox(16.4971, 80.6562))
        self.assertFalse(is_within_vijayawada_bbox(17.6868, 83.2185))
        self.assertEqual(get_city_center("Vijayawada"), (16.5062, 80.6480))
        fc = segments_to_feature_collection([{"id": 1, "code": "VJA-1", "name": "MG Rd", "geometry_coords": [[16.5, 80.6], [16.51, 80.62]]}])
        self.assertEqual(fc["type"], "FeatureCollection")
        self.assertLess(adjust_speed_for_weather(50.0, "Rain"), 50.0)
