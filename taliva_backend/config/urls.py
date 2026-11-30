from django.contrib import admin
from django.urls import include, path

from accounts.web_views import browser_activation
from config.views import health

urlpatterns = [
    path("dashboard/", include("dashboard.urls")),
    path("admin/", admin.site.urls),
    path("accounts/activate/", browser_activation, name="browser-account-activation"),
    path("api/v1/health/", health, name="health"),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/bookings/", include("bookings.urls")),
    path("api/v1/operators/", include("operators.urls")),
    path("api/v1/marketplace/", include("marketplace.urls")),
]
