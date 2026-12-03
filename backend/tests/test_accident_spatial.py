"""Unit tests for spatial density grid, clustering presets, and lighting risk."""
from django.test import SimpleTestCase
from apps.accidents.cluster_config import get_clustering_preset
from apps.accidents.density_grid import assign_grid_cell, build_grid_cell_polygon
from apps.accidents.temporal_stats import compute_lighting_risk_split


class AccidentSpatialUnitTests(SimpleTestCase):
    def test_grid_and_presets(self):
        preset = get_clustering_preset("corridor_standard")
        self.assertEqual(preset["algorithm"], "DBSCAN")
        row, col = assign_grid_cell(16.5062, 80.6480)
        poly = build_grid_cell_polygon(row, col)
        self.assertEqual(poly["type"], "Polygon")
        split = compute_lighting_risk_split([{"lighting_condition": "Daylight"}, {"lighting_condition": "Dark - Poorly Lit"}])
        self.assertEqual(split["daylight_pct"], 50.0)
