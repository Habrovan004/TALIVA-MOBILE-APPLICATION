from django.urls import path

from .views import (
    create_availability,
    create_listing,
    organization_availability,
    published_listing_availability,
    published_listings,
    update_availability_start_time,
    update_listing,
)

urlpatterns = [
    path("listings/", published_listings, name="published-listings"),
    path(
        "listings/<int:listing_id>/availability/",
        published_listing_availability,
        name="published-listing-availability",
    ),
    path("organizations/<int:organization_id>/listings/", create_listing, name="listing-create"),
    path(
        "organizations/<int:organization_id>/listings/<int:listing_id>/",
        update_listing,
        name="listing-update",
    ),
    path(
        "organizations/<int:organization_id>/listings/<int:listing_id>/availability/",
        organization_availability,
        name="availability-list",
    ),
    path(
        "organizations/<int:organization_id>/listings/<int:listing_id>/availability/create/",
        create_availability,
        name="availability-create",
    ),
    path(
        "organizations/<int:organization_id>/listings/<int:listing_id>/availability/"
        "<int:availability_id>/",
        update_availability_start_time,
        name="availability-start-time-update",
    ),
]
