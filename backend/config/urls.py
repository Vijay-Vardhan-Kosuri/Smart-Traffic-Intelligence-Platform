from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/geo/", include("apps.geospatial.urls")),
    path("api/v1/traffic/", include("apps.traffic.urls")),
    path("api/v1/accidents/", include("apps.accidents.urls")),
    path("api/v1/datasets/", include("apps.datasets.urls")),
    path("api/v1/ml/", include("apps.ml_models.urls")),
    path("api/v1/predictions/", include("apps.predictions.urls")),
    path("api/v1/routing/", include("apps.routing.urls")),
    path("api/v1/alerts/", include("apps.alerts.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
