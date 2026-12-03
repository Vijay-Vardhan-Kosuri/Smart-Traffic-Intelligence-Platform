"""Unit tests for road-graph degrees, incident penalties, and route CO2 estimates."""
from django.test import SimpleTestCase
from apps.routing.graph_stats import compute_node_degrees
from apps.routing.penalties import compute_incident_penalty, estimate_junction_delay
from apps.routing.emissions import estimate_route_co2_kg


class RoutingMetricsUnitTests(SimpleTestCase):
    def test_graph_penalties_and_co2(self):
        deg = compute_node_degrees([(1, 2), (2, 3), (1, 3)])
        self.assertEqual(deg[2], 2)
        self.assertEqual(compute_incident_penalty(1, True), 25.0)
        self.assertEqual(estimate_junction_delay(True), 1.4)
        self.assertGreater(estimate_route_co2_kg(5.0, 75.0), estimate_route_co2_kg(5.0, 10.0))
