"""Unit tests for dataset schemas, IQR outliers, and readiness grading."""
import pandas as pd
from django.test import SimpleTestCase
from apps.datasets.schemas import get_schema_definition
from apps.datasets.outliers import detect_iqr_outliers, clip_series_outliers
from apps.datasets.grading import grade_dataset_quality


class DatasetQualityUnitTests(SimpleTestCase):
    def test_outliers_and_schema(self):
        schema = get_schema_definition("historical_traffic")
        self.assertIn("vehicle_count", schema["required"])
        s = pd.Series([100, 110, 105, 115, 120, 9999])
        res = detect_iqr_outliers(s)
        self.assertEqual(res["outlier_count"], 1)
        clipped = clip_series_outliers(s)
        self.assertLess(clipped.max(), 9999)

    def test_readiness_grading(self):
        self.assertEqual(grade_dataset_quality(95.0, [])["grade"], "A")
        self.assertFalse(grade_dataset_quality(95.0, ["vehicle_count"])["ready_for_training"])
