from django.urls import path

from bookings.views import (
    accept_organization_booking,
    complete_organization_booking,
    organization_booking_detail,
    organization_bookings,
    reject_organization_booking,
)

from .views import (
    add_membership,
    organization_detail,
    review_application,
    review_verification,
    submit_application,
)

urlpatterns = [
    path("applications/", submit_application, name="operator-application-submit"),
    path(
        "applications/<int:application_id>/review/",
        review_application,
        name="operator-application-review",
    ),
    path(
        "organizations/<int:organization_id>/",
        organization_detail,
        name="operator-organization-detail",
    ),
    path(
        "organizations/<int:organization_id>/memberships/",
        add_membership,
        name="operator-membership-add",
    ),
    path(
        "organizations/<int:organization_id>/verification/",
        review_verification,
        name="operator-verification-review",
    ),
    path(
        "organizations/<int:organization_id>/bookings/",
        organization_bookings,
        name="operator-bookings",
    ),
    path(
        "organizations/<int:organization_id>/bookings/<int:booking_id>/",
        organization_booking_detail,
        name="operator-booking-detail",
    ),
    path(
        "organizations/<int:organization_id>/bookings/<int:booking_id>/accept/",
        accept_organization_booking,
        name="operator-booking-accept",
    ),
    path(
        "organizations/<int:organization_id>/bookings/<int:booking_id>/reject/",
        reject_organization_booking,
        name="operator-booking-reject",
    ),
    path(
        "organizations/<int:organization_id>/bookings/<int:booking_id>/complete/",
        complete_organization_booking,
        name="operator-booking-complete",
    ),
]
