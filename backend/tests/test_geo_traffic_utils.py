"""Unit tests for coordinate query parsing, Haversine distance, and congestion thresholds."""
from django.test import SimpleTestCase
from apps.geospatial.distance import haversine_km
from apps.traffic.geo_parser import parse_lat_lng
from apps.traffic.thresholds import classify_congestion_level


class GeoTrafficUnitTests(SimpleTestCase):
    def test_haversine_and_parser(self):
        coords = parse_lat_lng("16.4971, 80.6562")
        self.assertEqual(coords, (16.4971, 80.6562))
        dist = haversine_km(16.4971, 80.6562, 16.5187, 80.6199)
        self.assertGreater(dist, 3.0)
        self.assertEqual(classify_congestion_level(79.5), "Severe")
