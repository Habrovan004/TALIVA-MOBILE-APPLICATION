from django.contrib import admin
from django.urls import include, path

from config.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", health, name="health"),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/bookings/", include("bookings.urls")),
    path("api/v1/operators/", include("operators.urls")),
    path("api/v1/marketplace/", include("marketplace.urls")),
]
