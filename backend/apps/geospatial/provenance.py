"""Provenance label helpers ensuring transparent separation of demo vs verified data."""

PROVENANCE_LABELS = {
    "REAL_VERIFIED": "Real Verified Data",
    "PUBLIC_HISTORICAL": "Publicly Sourced Historical / OSM Data",
    "SYNTHETIC_DEMO": "Synthetic Demonstration Data",
    "MODEL_PREDICTED": "Model-Generated Prediction",
}


def describe_provenance(code: str) -> str:
    return PROVENANCE_LABELS.get(code, "Unclassified Source")
