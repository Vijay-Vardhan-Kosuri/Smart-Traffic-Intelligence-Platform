from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.accidents.views import (
    AccidentRecordViewSet,
    AccidentHotspotViewSet,
    AccidentAnalyticsView,
)

router = DefaultRouter()
router.register("records", AccidentRecordViewSet, basename="accident-records")
router.register("hotspots", AccidentHotspotViewSet, basename="accident-hotspots")

urlpatterns = [
    path("analytics/", AccidentAnalyticsView.as_view(), name="accident-analytics"),
    path("", include(router.urls)),
]
