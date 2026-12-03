"""Unit tests for peak windows, PCU equivalence, and Corridor Mobility Index."""
from django.test import SimpleTestCase
from apps.traffic.peak_windows import is_peak_traffic_hour, compute_peak_to_offpeak_ratio
from apps.traffic.vehicle_mix import compute_pcu_equivalent
from apps.traffic.corridor_index import compute_corridor_mobility_index


class TrafficAnalyticsUnitTests(SimpleTestCase):
    def test_peak_pcu_and_mobility_index(self):
        self.assertTrue(is_peak_traffic_hour(18))
        self.assertFalse(is_peak_traffic_hour(3))
        self.assertGreater(compute_peak_to_offpeak_ratio({9: 2400, 3: 400}), 1.0)
        self.assertEqual(compute_pcu_equivalent(100, 50, 10), 130.0)
        self.assertGreater(compute_corridor_mobility_index(45, 50, 20), 75.0)
