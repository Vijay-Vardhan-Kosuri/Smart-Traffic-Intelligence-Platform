from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ml_models.models import MLModel, ModelVersion, ModelTrainingRecord, PredictionLog
from apps.ml_models.serializers import (
    MLModelSerializer,
    ModelVersionSerializer,
    PredictionLogSerializer,
)
from apps.ml_models.pipeline import (
    train_congestion_model,
    train_accident_risk_model,
    train_peak_forecast_model,
)
from apps.core.permissions import HasPlatformPermission, user_has_permission
from apps.audit.services import log_audit_event


class MLModelViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MLModel.objects.prefetch_related("versions", "versions__training_records").all()
    serializer_class = MLModelSerializer
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "ml.view"
    pagination_class = None


class ModelVersionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ModelVersion.objects.select_related(
        "ml_model", "submitted_by", "approved_by"
    ).prefetch_related("training_records").all()
    serializer_class = ModelVersionSerializer
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "ml.view"
    filterset_fields = ["ml_model__task_type", "approval_status", "is_active"]

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        if not user_has_permission(request.user, "ml.train"):
            return Response({"message": "Requires ML training permission."}, status=403)
        ver = self.get_object()
        ver.approval_status = "submitted"
        ver.submitted_by = request.user
        ver.notes = request.data.get("notes", ver.notes)
        ver.save(update_fields=["approval_status", "submitted_by", "notes"])
        log_audit_event(
            action_type="MODEL_SUBMITTED_FOR_APPROVAL",
            module="ml_models",
            description=f"Submitted {ver.ml_model.name} {ver.version_tag} for Super Admin approval.",
            actor=request.user,
            request=request,
            target_type="ModelVersion",
            target_id=ver.id,
        )
        return Response(ModelVersionSerializer(ver).data)

    @action(detail=True, methods=["post"])
    def approve_activate(self, request, pk=None):
        if not user_has_permission(request.user, "ml.approve"):
            return Response(
                {"message": "Only Super Admin can approve and activate production ML models."},
                status=403,
            )
        ver = self.get_object()
        ModelVersion.objects.filter(
            ml_model__task_type=ver.ml_model.task_type, is_active=True
        ).update(is_active=False)
        ver.approval_status = "approved"
        ver.is_active = True
        ver.approved_by = request.user
        ver.approved_at = timezone.now()
        ver.save(update_fields=["approval_status", "is_active", "approved_by", "approved_at"])
        log_audit_event(
            action_type="MODEL_APPROVED_ACTIVATED",
            module="ml_models",
            description=f"Super Admin approved and activated {ver.ml_model.name} {ver.version_tag}.",
            actor=request.user,
            request=request,
            target_type="ModelVersion",
            target_id=ver.id,
        )
        return Response(ModelVersionSerializer(ver).data)

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        if not user_has_permission(request.user, "ml.approve"):
            return Response(
                {"message": "Only Super Admin can deactivate deployed ML models."},
                status=403,
            )
        ver = self.get_object()
        ver.is_active = False
        ver.save(update_fields=["is_active"])
        log_audit_event(
            action_type="MODEL_DEACTIVATED",
            module="ml_models",
            description=f"Deactivated {ver.ml_model.name} {ver.version_tag}.",
            actor=request.user,
            request=request,
            target_type="ModelVersion",
            target_id=ver.id,
        )
        return Response(ModelVersionSerializer(ver).data)


class TrainMLModelView(APIView):
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "ml.train"

    def post(self, request):
        task_type = request.data.get("task_type", "congestion_regression")
        algorithm = request.data.get("algorithm", "xgboost_regressor")
        city_id = request.data.get("city_id")
        can_auto_activate = user_has_permission(request.user, "ml.approve") and bool(
            request.data.get("activate_immediately", False)
        )

        try:
            if task_type == "congestion_regression":
                ver = train_congestion_model(
                    algorithm=algorithm,
                    user=request.user,
                    city_id=city_id,
                    auto_approve_activate=can_auto_activate,
                    n_estimators=int(request.data.get("n_estimators", 120)),
                    max_depth=int(request.data.get("max_depth", 8)),
                    learning_rate=float(request.data.get("learning_rate", 0.08)),
                )
            elif task_type == "accident_classification":
                ver = train_accident_risk_model(
                    algorithm=algorithm,
                    user=request.user,
                    city_id=city_id,
                    auto_approve_activate=can_auto_activate,
                )
            elif task_type == "peak_forecasting":
                ver = train_peak_forecast_model(
                    user=request.user,
                    city_id=city_id,
                    auto_approve_activate=can_auto_activate,
                )
            else:
                return Response({"message": f"Unknown task_type: {task_type}"}, status=400)
        except ValueError as exc:
            return Response({"message": str(exc)}, status=400)

        log_audit_event(
            action_type="MODEL_TRAINED",
            module="ml_models",
            description=f"Trained {ver.ml_model.name} {ver.version_tag} (active={ver.is_active}).",
            actor=request.user,
            request=request,
            target_type="ModelVersion",
            target_id=ver.id,
            metadata=ver.metrics_json,
        )
        return Response(ModelVersionSerializer(ver).data, status=status.HTTP_201_CREATED)


class PredictionLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PredictionLog.objects.select_related("model_version", "model_version__ml_model", "requested_by").all()
    serializer_class = PredictionLogSerializer
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "ml.view"
    filterset_fields = ["task_type"]
