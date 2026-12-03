from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.datasets.views import DatasetViewSet

router = DefaultRouter()
router.register("", DatasetViewSet, basename="datasets")

urlpatterns = [
    path("", include(router.urls)),
]
