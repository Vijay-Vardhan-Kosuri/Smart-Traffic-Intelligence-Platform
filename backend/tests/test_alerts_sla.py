"""Unit tests for incident SLA deadlines and congestion alert rules."""
from datetime import datetime, timezone
from django.test import SimpleTestCase
from apps.alerts.sla import get_sla_deadline
from apps.alerts.rules import should_trigger_congestion_alert, classify_alert_severity


class AlertRulesUnitTests(SimpleTestCase):
    def test_sla_deadline_and_severity(self):
        now = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
        deadline = get_sla_deadline(now, "critical")
        self.assertEqual((deadline - now).seconds // 60, 20)
        self.assertTrue(should_trigger_congestion_alert(82.0))
        self.assertEqual(classify_alert_severity(86.0), "critical")
