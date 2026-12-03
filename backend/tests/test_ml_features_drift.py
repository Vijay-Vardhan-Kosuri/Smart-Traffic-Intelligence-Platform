"""Unit tests for cyclical encoders, drift monitor, and confidence intervals."""
from django.test import SimpleTestCase
from apps.ml_models.features import encode_cyclical_hour, encode_cyclical_weekday
from apps.ml_models.drift import compute_mean_shift_z
from apps.predictions.intervals import compute_forecast_bounds
from apps.predictions.batch_utils import sort_corridors_by_risk


class MLFeaturesDriftUnitTests(SimpleTestCase):
    def test_cyclical_and_drift(self):
        s0, c0 = encode_cyclical_hour(0)
        s24, c24 = encode_cyclical_hour(24)
        self.assertEqual((s0, c0), (s24, c24))
        self.assertEqual(len(encode_cyclical_weekday(3)), 2)
        self.assertGreater(compute_mean_shift_z([10, 12, 11], [25, 27, 26]), 2.0)
        lo, hi = compute_forecast_bounds(500.0, 40.0, 2)
        self.assertLess(lo, 500.0)
        self.assertGreater(hi, 500.0)
        ranked = sort_corridors_by_risk([{"risk_score": 20}, {"risk_score": 85}], top_n=1)
        self.assertEqual(ranked[0]["risk_score"], 85)
