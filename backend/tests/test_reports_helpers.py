"""Unit tests for report format validation and provenance description helpers."""
from django.test import SimpleTestCase
from apps.reports.exporters import is_supported_export_format, build_report_metadata_footer
from apps.geospatial.provenance import describe_provenance


class ReportHelpersUnitTests(SimpleTestCase):
    def test_report_formats_and_provenance(self):
        self.assertTrue(is_supported_export_format("pdf"))
        self.assertTrue(is_supported_export_format("xlsx"))
        self.assertFalse(is_supported_export_format("docx"))
        meta = build_report_metadata_footer("Vijayawada", "city_traffic_summary")
        self.assertEqual(meta["city"], "Vijayawada")
        self.assertIn("Synthetic", describe_provenance("SYNTHETIC_DEMO"))
