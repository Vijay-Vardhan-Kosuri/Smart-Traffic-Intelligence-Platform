from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.ml_models.views import (
    MLModelViewSet,
    ModelVersionViewSet,
    TrainMLModelView,
    PredictionLogViewSet,
)

router = DefaultRouter()
router.register("models", MLModelViewSet, basename="ml-models")
router.register("versions", ModelVersionViewSet, basename="ml-versions")
router.register("prediction-logs", PredictionLogViewSet, basename="ml-prediction-logs")

urlpatterns = [
    path("train/", TrainMLModelView.as_view(), name="ml-train"),
    path("", include(router.urls)),
]
