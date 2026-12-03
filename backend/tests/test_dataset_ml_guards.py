"""Unit tests for dataset file validation and chronological split guards."""
from django.test import SimpleTestCase
from apps.datasets.validators import validate_dataset_upload
from apps.ml_models.validation import chronological_split_indices


class DatasetMLGuardsTests(SimpleTestCase):
    def test_upload_and_split(self):
        ok, _ = validate_dataset_upload("vja_traffic.csv", 1024)
        self.assertTrue(ok)
        bad, _ = validate_dataset_upload("bad.exe", 1024)
        self.assertFalse(bad)
        tr, te = chronological_split_indices(100, 0.8)
        self.assertEqual((tr, te), (80, 20))
