"""Dataset readiness grading (A-D) based on quality score and missing-value density."""


def grade_dataset_quality(quality_score: float, missing_required: list) -> dict:
    if missing_required:
        return {"grade": "D", "ready_for_training": False, "recommendation": "Supply missing required schema columns."}
    if quality_score >= 92.0:
        return {"grade": "A", "ready_for_training": True, "recommendation": "Production-ready for ML training."}
    if quality_score >= 78.0:
        return {"grade": "B", "ready_for_training": True, "recommendation": "Recommended to run automated missing-value imputation."}
    return {"grade": "C", "ready_for_training": False, "recommendation": "Run deduplication and missing-value cleaning before training."}
