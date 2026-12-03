"""Spatial grid binning over Vijayawada coordinates using Shapely."""
from shapely.geometry import box


def assign_grid_cell(lat: float, lng: float, cell_deg: float = 0.01) -> tuple[int, int]:
    row = int(lat / cell_deg)
    col = int(lng / cell_deg)
    return row, col
