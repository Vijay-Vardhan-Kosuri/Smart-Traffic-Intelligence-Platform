"""Spatial grid binning over Vijayawada coordinates using Shapely."""
from shapely.geometry import box


def assign_grid_cell(lat: float, lng: float, cell_deg: float = 0.01) -> tuple[int, int]:
    row = int(lat / cell_deg)
    col = int(lng / cell_deg)
    return row, col


def build_grid_cell_polygon(row: int, col: int, cell_deg: float = 0.01) -> dict:
    min_lat, min_lng = row * cell_deg, col * cell_deg
    poly = box(min_lng, min_lat, min_lng + cell_deg, min_lat + cell_deg)
    return {"type": "Polygon", "coordinates": [list(poly.exterior.coords)]}
