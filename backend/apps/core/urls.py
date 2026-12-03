from django.urls import path
from apps.core.views import HealthCheckView, DashboardOverviewView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("dashboard/overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
]
