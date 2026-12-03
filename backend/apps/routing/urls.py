from django.urls import path
from apps.routing.views import RecommendRouteView

urlpatterns = [
    path("recommend/", RecommendRouteView.as_view(), name="recommend-route"),
]
