from django.urls import path
from apps.predictions.views import (
    CongestionPredictView,
    AccidentRiskPredictView,
    PeakForecastView,
)

urlpatterns = [
    path("congestion/", CongestionPredictView.as_view(), name="predict-congestion"),
    path("accident-risk/", AccidentRiskPredictView.as_view(), name="predict-accident-risk"),
    path("peak-forecast/", PeakForecastView.as_view(), name="peak-forecast"),
]
