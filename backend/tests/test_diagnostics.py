"""Unit tests for platform runtime diagnostics and preflight utilities."""
from django.test import TestCase
from apps.audit.health import collect_platform_diagnostics
from config.preflight import get_active_db_mode


class DiagnosticsUnitTests(TestCase):
    def test_diagnostics_payload(self):
        diag = collect_platform_diagnostics()
        self.assertTrue(diag["database_connected"])
        self.assertIn(get_active_db_mode(), ("sqlite", "mysql"))
