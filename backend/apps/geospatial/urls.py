from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.geospatial.views import (
    CityViewSet,
    LocationViewSet,
    RoadSegmentViewSet,
    WeatherObservationViewSet,
    MapLayersView,
)

router = DefaultRouter()
router.register("cities", CityViewSet, basename="cities")
router.register("locations", LocationViewSet, basename="locations")
router.register("segments", RoadSegmentViewSet, basename="road-segments")
router.register("weather", WeatherObservationViewSet, basename="weather")

urlpatterns = [
    path("map-layers/", MapLayersView.as_view(), name="map-layers"),
    path("", include(router.urls)),
]
