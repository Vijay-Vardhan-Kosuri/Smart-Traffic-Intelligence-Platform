# Geospatial Clustering & Alternative Route Engine

- **DBSCAN**: Haversine distance over radian coordinates (`eps_km=0.55`, `min_samples=3`) with `GeoPandas` + `Shapely` convex-hull buffer polygons.
- **K-Means**: Centroid-based cluster partitioning for macro zone comparison.
- **Routing**: Penalty-diversified Dijkstra pathfinder minimizing estimated travel time, predicted congestion, and accident risk exposure while avoiding road closures.
