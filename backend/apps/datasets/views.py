import os
import uuid
from django.conf import settings
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.datasets.models import Dataset, DatasetVersion
from apps.datasets.serializers import DatasetSerializer, DatasetVersionSerializer
from apps.datasets.processor import (
    load_dataframe,
    analyze_dataframe,
    clean_and_transform_dataframe,
)
from apps.geospatial.models import City
from apps.core.permissions import HasPlatformPermission, user_has_permission
from apps.audit.services import log_audit_event


class DatasetViewSet(viewsets.ModelViewSet):
    queryset = Dataset.objects.select_related("city", "created_by").prefetch_related("versions").all()
    serializer_class = DatasetSerializer
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    required_permissions_by_method = {
        "GET": "datasets.view",
        "POST": "datasets.upload",
        "PATCH": "datasets.upload",
        "DELETE": "datasets.manage",
    }
    filterset_fields = ["dataset_type", "city", "data_source_type"]
    search_fields = ["name", "source_name", "description"]

    @action(detail=False, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request):
        if not user_has_permission(request.user, "datasets.upload"):
            return Response({"message": "Dataset upload permission required."}, status=403)

        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"message": "No file uploaded."}, status=400)

        ext = os.path.splitext(file_obj.name)[1].lower().lstrip(".")
        if ext not in ("csv", "xlsx", "xls"):
            return Response(
                {"message": "Unsupported file format. Upload CSV or Excel (.xlsx/.xls)."},
                status=400,
            )

        name = request.data.get("name") or os.path.splitext(file_obj.name)[0]
        dataset_type = request.data.get("dataset_type", "historical_traffic")
        city_id = request.data.get("city")
        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first()
        )
        if not city:
            return Response({"message": "Valid city is required."}, status=400)

        os.makedirs(settings.DATASETS_UPLOAD_DIR, exist_ok=True)
        unique_name = f"{uuid.uuid4().hex}_{file_obj.name}"
        dest_path = os.path.join(settings.DATASETS_UPLOAD_DIR, unique_name)
        with open(dest_path, "wb+") as dest:
            for chunk in file_obj.chunks():
                dest.write(chunk)

        try:
            df = load_dataframe(dest_path)
            analysis = analyze_dataframe(df, dataset_type)
        except Exception as exc:
            return Response({"message": f"Failed to parse dataset: {exc}"}, status=400)

        dataset = Dataset.objects.create(
            name=name,
            dataset_type=dataset_type,
            city=city,
            description=request.data.get("description", ""),
            data_source_type=request.data.get("data_source_type", "PUBLIC_HISTORICAL"),
            source_name=request.data.get("source_name", file_obj.name),
            collection_date=request.data.get("collection_date") or timezone.now().date(),
            geographical_coverage=request.data.get("geographical_coverage", city.name),
            reliability_score=float(request.data.get("reliability_score", 0.85)),
            current_version_number=1,
            created_by=request.user,
        )

        version = DatasetVersion.objects.create(
            dataset=dataset,
            version_number=1,
            file_path=dest_path,
            original_filename=file_obj.name,
            file_format=ext,
            row_count=analysis["row_count"],
            column_count=analysis["column_count"],
            columns_json=analysis["columns"],
            missing_values_count=analysis["missing_values_count"],
            duplicate_rows_count=analysis["duplicate_rows_count"],
            quality_score=analysis["quality_score"],
            quality_report_json=analysis["quality_report"],
            selected_features_json=analysis["columns"],
            validation_status=analysis["validation_status"],
            uploaded_by=request.user,
        )

        log_audit_event(
            action_type="DATASET_UPLOADED",
            module="datasets",
            description=f"Uploaded dataset '{dataset.name}' ({version.row_count} rows, quality={version.quality_score}%).",
            actor=request.user,
            request=request,
            target_type="Dataset",
            target_id=dataset.id,
        )
        return Response(DatasetSerializer(dataset).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def versions(self, request, pk=None):
        dataset = self.get_object()
        return Response(DatasetVersionSerializer(dataset.versions.all(), many=True).data)

    @action(detail=True, methods=["post"])
    def clean(self, request, pk=None):
        if not user_has_permission(request.user, "datasets.upload"):
            return Response({"message": "Dataset modification permission required."}, status=403)
        dataset = self.get_object()
        latest = dataset.versions.first()
        if not latest or not os.path.exists(latest.file_path):
            return Response({"message": "Source dataset file not found on disk."}, status=404)

        drop_duplicates = bool(request.data.get("drop_duplicates", True))
        fill_missing = request.data.get("fill_missing", "median_mode")
        selected_features = request.data.get("selected_features") or None
        extract_time_features = bool(request.data.get("extract_time_features", True))

        next_ver_num = dataset.current_version_number + 1
        cleaned_filename = f"cleaned_ds{dataset.id}_v{next_ver_num}.csv"
        cleaned_path = os.path.join(settings.DATASETS_UPLOAD_DIR, cleaned_filename)

        df_cleaned, actions = clean_and_transform_dataframe(
            file_path=latest.file_path,
            output_path=cleaned_path,
            drop_duplicates=drop_duplicates,
            fill_missing=fill_missing,
            selected_features=selected_features,
            extract_time_features=extract_time_features,
        )
        analysis = analyze_dataframe(df_cleaned, dataset.dataset_type)

        new_ver = DatasetVersion.objects.create(
            dataset=dataset,
            version_number=next_ver_num,
            file_path=cleaned_path,
            original_filename=cleaned_filename,
            file_format="csv",
            row_count=analysis["row_count"],
            column_count=analysis["column_count"],
            columns_json=analysis["columns"],
            missing_values_count=analysis["missing_values_count"],
            duplicate_rows_count=analysis["duplicate_rows_count"],
            quality_score=analysis["quality_score"],
            quality_report_json=analysis["quality_report"],
            cleaning_applied_json={
                "drop_duplicates": drop_duplicates,
                "fill_missing": fill_missing,
                "extract_time_features": extract_time_features,
            },
            selected_features_json=analysis["columns"],
            transformation_log_json=actions,
            validation_status="cleaned",
            uploaded_by=request.user,
        )
        dataset.current_version_number = next_ver_num
        dataset.save(update_fields=["current_version_number", "updated_at"])

        log_audit_event(
            action_type="DATASET_CLEANED",
            module="datasets",
            description=f"Cleaned dataset '{dataset.name}' -> v{next_ver_num} (quality={new_ver.quality_score}%).",
            actor=request.user,
            request=request,
            target_type="DatasetVersion",
            target_id=new_ver.id,
        )
        return Response(DatasetVersionSerializer(new_ver).data)
