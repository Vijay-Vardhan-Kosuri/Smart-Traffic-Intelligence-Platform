from django.db import models
from django.conf import settings
from apps.datasets.models import DatasetVersion


class MLModel(models.Model):
    TASK_TYPES = [
        ("congestion_regression", "Traffic Congestion Regression"),
        ("accident_classification", "Accident Risk Classification"),
        ("peak_forecasting", "Peak Traffic Time-Series Forecasting"),
    ]
    ALGORITHMS = [
        ("random_forest_regressor", "Random Forest Regressor"),
        ("xgboost_regressor", "XGBoost Regressor"),
        ("sarimax_forecast", "Time-Series Forecasting (SARIMAX/Holt-Winters)"),
        ("logistic_regression", "Logistic Regression"),
        ("random_forest_classifier", "Random Forest Classifier"),
        ("xgboost_classifier", "XGBoost Classifier"),
    ]

    name = models.CharField(max_length=160, unique=True)
    task_type = models.CharField(max_length=40, choices=TASK_TYPES, db_index=True)
    algorithm = models.CharField(max_length=40, choices=ALGORITHMS, db_index=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ml_models"
        ordering = ["task_type", "name"]

    def __str__(self):
        return f"{self.name} ({self.algorithm})"


class ModelVersion(models.Model):
    APPROVAL_STATUS = [
        ("draft", "Draft"),
        ("submitted", "Submitted for Approval"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    ml_model = models.ForeignKey(MLModel, on_delete=models.CASCADE, related_name="versions")
    version_tag = models.CharField(max_length=40)
    dataset_version = models.ForeignKey(
        DatasetVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    artifact_path = models.CharField(max_length=500, blank=True)
    feature_columns_json = models.JSONField(default=list)
    feature_importance_json = models.JSONField(default=list)
    hyperparameters_json = models.JSONField(default=dict)
    metrics_json = models.JSONField(default=dict)
    split_strategy = models.CharField(
        max_length=120, default="Chronological 80/20 Train-Test Split"
    )
    train_rows = models.PositiveIntegerField(default=0)
    test_rows = models.PositiveIntegerField(default=0)
    approval_status = models.CharField(
        max_length=20, choices=APPROVAL_STATUS, default="draft", db_index=True
    )
    is_active = models.BooleanField(default=False, db_index=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="submitted_model_versions",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_model_versions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ml_model_versions"
        unique_together = ("ml_model", "version_tag")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["approval_status", "is_active"], name="idx_ml_ver_status_active"),
        ]


class ModelTrainingRecord(models.Model):
    STATUS_CHOICES = [
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.CASCADE, related_name="training_records"
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="completed")
    log_text = models.TextField(blank=True)
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )

    class Meta:
        db_table = "ml_training_records"
        ordering = ["-started_at"]


class PredictionLog(models.Model):
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    task_type = models.CharField(max_length=40)
    road_segment_id = models.IntegerField(null=True, blank=True)
    input_payload_json = models.JSONField(default=dict)
    output_payload_json = models.JSONField(default=dict)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ml_prediction_logs"
        ordering = ["-created_at"]
