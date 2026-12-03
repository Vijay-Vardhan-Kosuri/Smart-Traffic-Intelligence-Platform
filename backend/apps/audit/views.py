from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import connection
from apps.audit.models import AuditLog, SystemSetting, APIConfiguration
from apps.audit.serializers import (
    AuditLogSerializer,
    SystemSettingSerializer,
    APIConfigurationSerializer,
)
from apps.audit.services import log_audit_event
from apps.core.permissions import IsSuperAdmin


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    filterset_fields = ["action_type", "module", "actor_role", "status"]
    search_fields = ["actor_username", "description", "action_type", "target_type"]


class SystemSettingViewSet(viewsets.ModelViewSet):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    pagination_class = None

    def perform_update(self, serializer):
        obj = serializer.save(updated_by=self.request.user)
        log_audit_event(
            action_type="SYSTEM_SETTING_UPDATED",
            module="system",
            description=f"Updated system setting '{obj.key}'.",
            actor=self.request.user,
            request=self.request,
            target_type="SystemSetting",
            target_id=obj.id,
        )


class APIConfigurationViewSet(viewsets.ModelViewSet):
    queryset = APIConfiguration.objects.all()
    serializer_class = APIConfigurationSerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    pagination_class = None

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit_event(
            action_type="API_CONFIG_UPDATED",
            module="system",
            description=f"Updated API integration '{obj.name}' (enabled={obj.is_enabled}).",
            actor=self.request.user,
            request=self.request,
            target_type="APIConfiguration",
            target_id=obj.id,
        )


class SystemHealthView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        import psutil
        from apps.accounts.models import User
        from apps.datasets.models import Dataset
        from apps.ml_models.models import ModelVersion

        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False

        return Response(
            {
                "status": "healthy" if db_ok else "degraded",
                "database": {"connected": db_ok, "engine": connection.vendor},
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "active_users": User.objects.filter(is_active=True).count(),
                "total_datasets": Dataset.objects.count(),
                "active_ml_models": ModelVersion.objects.filter(is_active=True).count(),
                "total_audit_events": AuditLog.objects.count(),
            }
        )
