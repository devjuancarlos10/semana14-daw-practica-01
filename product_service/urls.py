from django.contrib import admin
from django.urls import include, path

from api.health import health
from api.views import DashboardView

urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("health/", health, name="health"),
    path("api/", include("api.urls")),
    path("admin/", admin.site.urls),
]
