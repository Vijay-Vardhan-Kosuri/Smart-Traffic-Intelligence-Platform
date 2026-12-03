"""DBSCAN & K-Means clustering hyperparameter presets for urban road safety analysis."""

CLUSTERING_PRESETS = {
    "junction_micro": {"algorithm": "DBSCAN", "eps_km": 0.30, "min_samples": 3},
    "corridor_standard": {"algorithm": "DBSCAN", "eps_km": 0.55, "min_samples": 3},
    "city_zones": {"algorithm": "KMEANS", "n_clusters": 6},
}


def get_clustering_preset(name: str) -> dict:
    return CLUSTERING_PRESETS.get(name, CLUSTERING_PRESETS["corridor_standard"]).copy()
