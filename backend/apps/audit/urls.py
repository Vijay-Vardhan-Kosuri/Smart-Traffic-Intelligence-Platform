from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.audit.views import (
    AuditLogViewSet,
    SystemSettingViewSet,
    APIConfigurationViewSet,
    SystemHealthView,
)

router = DefaultRouter()
router.register("logs", AuditLogViewSet, basename="audit-logs")
router.register("settings", SystemSettingViewSet, basename="system-settings")
router.register("api-configs", APIConfigurationViewSet, basename="api-configs")

urlpatterns = [
    path("health/", SystemHealthView.as_view(), name="system-health"),
    path("", include(router.urls)),
]
