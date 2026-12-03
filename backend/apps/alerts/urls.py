from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.alerts.views import TrafficAlertViewSet, IncidentViewSet

router = DefaultRouter()
router.register("traffic-alerts", TrafficAlertViewSet, basename="traffic-alerts")
router.register("incidents", IncidentViewSet, basename="incidents")

urlpatterns = [
    path("", include(router.urls)),
]
