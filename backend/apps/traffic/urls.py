from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.traffic.views import (
    TrafficObservationViewSet,
    TrafficAutocompleteView,
    TrafficIntelligenceSearchView,
)

router = DefaultRouter()
router.register("observations", TrafficObservationViewSet, basename="traffic-observations")

urlpatterns = [
    path("autocomplete/", TrafficAutocompleteView.as_view(), name="traffic-autocomplete"),
    path("search/", TrafficIntelligenceSearchView.as_view(), name="traffic-search"),
    path("", include(router.urls)),
]
