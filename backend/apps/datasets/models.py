from django.db import models
from django.conf import settings
from apps.geospatial.models import City, DATA_SOURCE_CHOICES


class Dataset(models.Model):
    DATASET_TYPES = [
        ("historical_traffic", "Historical Traffic"),
        ("vehicle_counts", "Vehicle Counts"),
        ("road_networks", "Road Networks"),
        ("accident_records", "Accident Records"),
        ("weather_observations", "Weather Observations"),
        ("traffic_incidents", "Traffic Incidents"),
    ]

    name = models.CharField(max_length=180, db_index=True)
    dataset_type = models.CharField(max_length=40, choices=DATASET_TYPES, db_index=True)
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="datasets")
    description = models.TextField(blank=True)
    data_source_type = models.CharField(
        max_length=30, choices=DATA_SOURCE_CHOICES, default="PUBLIC_HISTORICAL"
    )
    source_name = models.CharField(max_length=180, default="Uploaded CSV/Excel Dataset")
    collection_date = models.DateField(null=True, blank=True)
    geographical_coverage = models.CharField(max_length=180, default="Vijayawada")
    reliability_score = models.FloatField(default=0.80)
    current_version_number = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="datasets_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "data_datasets"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.name} ({self.get_dataset_type_display()})"


class DatasetVersion(models.Model):
    VALIDATION_STATUS = [
        ("pending", "Pending"),
        ("validated", "Validated"),
        ("cleaned", "Cleaned & Transformed"),
        ("failed", "Validation Failed"),
    ]

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField(default=1)
    file_path = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255)
    file_format = models.CharField(max_length=16, default="csv")
    row_count = models.PositiveIntegerField(default=0)
    column_count = models.PositiveIntegerField(default=0)
    columns_json = models.JSONField(default=list)
    missing_values_count = models.PositiveIntegerField(default=0)
    duplicate_rows_count = models.PositiveIntegerField(default=0)
    quality_score = models.FloatField(default=0.0)
    quality_report_json = models.JSONField(default=dict)
    cleaning_applied_json = models.JSONField(default=dict)
    selected_features_json = models.JSONField(default=list)
    transformation_log_json = models.JSONField(default=list)
    validation_status = models.CharField(
        max_length=20, choices=VALIDATION_STATUS, default="pending"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "data_dataset_versions"
        unique_together = ("dataset", "version_number")
        ordering = ["-version_number"]
