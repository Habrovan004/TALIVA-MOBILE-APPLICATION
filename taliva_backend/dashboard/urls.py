from django.urls import path

from .views import DashboardLoginView, logout_view, overview
from .views_audit import audit_logs
from .views_bookings import booking_detail, booking_transition, bookings
from .views_customers import customer_detail, customer_status, customers
from .views_marketplace import (
    categories,
    category_edit,
    destination_edit,
    destinations,
    listing_decision,
    listing_detail,
    listing_image,
    listing_image_delete,
    listing_image_upload,
    listings,
)
from .views_operators import (
    application_review,
    operator_detail,
    operator_document,
    operators,
    organization_status,
    verification_review,
)
from .views_system import notifications, system_overview
from .views_users import (
    user_activation_resend,
    user_create,
    user_delete,
    user_detail,
    user_edit,
    user_password_reset,
    user_status,
    users,
)

app_name = "dashboard"

urlpatterns = [
    path("login/", DashboardLoginView.as_view(), name="login"),
    path("logout/", logout_view, name="logout"),
    path("", overview, name="overview"),
    path("customers/", customers, name="customers"),
    path("customers/<int:customer_id>/", customer_detail, name="customer-detail"),
    path("customers/<int:customer_id>/status/", customer_status, name="customer-status"),
    path("users/", users, name="users"),
    path("users/create/", user_create, name="user-create"),
    path("users/<int:user_id>/", user_detail, name="user-detail"),
    path("users/<int:user_id>/delete/", user_delete, name="user-delete"),
    path("users/<int:user_id>/edit/", user_edit, name="user-edit"),
    path("users/<int:user_id>/status/", user_status, name="user-status"),
    path("users/<int:user_id>/password-reset/", user_password_reset, name="user-password-reset"),
    path("users/<int:user_id>/activation-resend/", user_activation_resend, name="user-activation-resend"),
    path("operators/", operators, name="operators"),
    path("operators/<int:organization_id>/", operator_detail, name="operator-detail"),
    path("operators/<int:organization_id>/application-review/", application_review, name="application-review"),
    path("operators/<int:organization_id>/verification-review/", verification_review, name="verification-review"),
    path("operators/<int:organization_id>/status/", organization_status, name="organization-status"),
    path("operator-documents/<int:document_id>/", operator_document, name="operator-document"),
    path("bookings/", bookings, name="bookings"),
    path("bookings/<int:booking_id>/", booking_detail, name="booking-detail"),
    path("bookings/<int:booking_id>/transition/", booking_transition, name="booking-transition"),
    path("listings/", listings, name="listings"),
    path("listings/<int:listing_id>/", listing_detail, name="listing-detail"),
    path("listings/<int:listing_id>/decision/", listing_decision, name="listing-decision"),
    path("listings/<int:listing_id>/images/", listing_image_upload, name="listing-image-upload"),
    path("listings/<int:listing_id>/images/<int:image_id>/remove/", listing_image_delete, name="listing-image-delete"),
    path("listing-images/<int:image_id>/", listing_image, name="listing-image"),
    path("destinations/", destinations, name="destinations"),
    path("destinations/<int:destination_id>/edit/", destination_edit, name="destination-edit"),
    path("categories/", categories, name="categories"),
    path("categories/<int:category_id>/edit/", category_edit, name="category-edit"),
    path("audit-logs/", audit_logs, name="audit-logs"),
    path("system/", system_overview, name="system"),
    path("notifications/", notifications, name="notifications"),
]

