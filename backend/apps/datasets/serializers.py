from rest_framework import serializers
from apps.datasets.models import Dataset, DatasetVersion


class DatasetVersionSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.username", read_only=True)

    class Meta:
        model = DatasetVersion
        fields = "__all__"


class DatasetSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.username", read_only=True)
    latest_version = serializers.SerializerMethodField()

    class Meta:
        model = Dataset
        fields = "__all__"

    def get_latest_version(self, obj):
        ver = obj.versions.first()
        return DatasetVersionSerializer(ver).data if ver else None
