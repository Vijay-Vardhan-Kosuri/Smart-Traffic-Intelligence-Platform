from rest_framework import serializers
from apps.ml_models.models import MLModel, ModelVersion, ModelTrainingRecord, PredictionLog


class ModelTrainingRecordSerializer(serializers.ModelSerializer):
    triggered_by_name = serializers.CharField(source="triggered_by.username", read_only=True)

    class Meta:
        model = ModelTrainingRecord
        fields = "__all__"


class ModelVersionSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="ml_model.name", read_only=True)
    task_type = serializers.CharField(source="ml_model.task_type", read_only=True)
    algorithm = serializers.CharField(source="ml_model.algorithm", read_only=True)
    submitted_by_name = serializers.CharField(source="submitted_by.username", read_only=True)
    approved_by_name = serializers.CharField(source="approved_by.username", read_only=True)
    training_records = ModelTrainingRecordSerializer(many=True, read_only=True)

    class Meta:
        model = ModelVersion
        fields = "__all__"


class MLModelSerializer(serializers.ModelSerializer):
    versions = ModelVersionSerializer(many=True, read_only=True)

    class Meta:
        model = MLModel
        fields = "__all__"


class PredictionLogSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model_version.ml_model.name", read_only=True)
    version_tag = serializers.CharField(source="model_version.version_tag", read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.username", read_only=True)

    class Meta:
        model = PredictionLog
        fields = "__all__"
