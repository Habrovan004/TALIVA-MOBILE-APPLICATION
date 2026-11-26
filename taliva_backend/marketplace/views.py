from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from operators.models import OperatorMembership

from .models import Listing, ListingAvailability
from .permissions import IsOrganizationContentManager
from .serializers import (
    ListingAvailabilitySerializer,
    ListingAvailabilityStartTimeSerializer,
    ListingSerializer,
    PublicListingAvailabilitySerializer,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def published_listings(request):
    listings = Listing.objects.filter(
        status=Listing.Status.PUBLISHED,
        organization__status="active",
        organization__verification__status="approved",
    ).prefetch_related("destinations", "images")
    return Response(ListingSerializer(listings, many=True).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def published_listing_availability(request, listing_id):
    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        status=Listing.Status.PUBLISHED,
        organization__status="active",
        organization__verification__status="approved",
    )
    availability = listing.availability.filter(
        start_date__gte=timezone.localdate(),
        end_date__gte=timezone.localdate(),
        available_capacity__gt=0,
    )
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(availability, request)
    return paginator.get_paginated_response(
        PublicListingAvailabilitySerializer(page, many=True).data
    )


@api_view(["POST"])
@permission_classes([IsOrganizationContentManager])
def create_listing(request, organization_id):
    serializer = ListingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        listing = serializer.save(organization_id=organization_id)
    except ValidationError as exc:
        return Response(exc.message_dict, status=status.HTTP_400_BAD_REQUEST)
    return Response(ListingSerializer(listing).data, status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
@permission_classes([IsOrganizationContentManager])
def update_listing(request, organization_id, listing_id):
    listing = get_object_or_404(
        Listing,
        pk=listing_id,
        organization_id=organization_id,
    )
    serializer = ListingSerializer(listing, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    try:
        listing = serializer.save()
    except ValidationError as exc:
        return Response(exc.message_dict, status=status.HTTP_400_BAD_REQUEST)
    return Response(ListingSerializer(listing).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def organization_availability(request, organization_id, listing_id):
    membership_exists = OperatorMembership.objects.filter(
        organization_id=organization_id,
        user=request.user,
        is_active=True,
    ).exists()
    if not membership_exists:
        return Response(
            {
                "code": "organization_access_denied",
                "message": "You do not belong to this organization.",
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    listing = get_object_or_404(Listing, pk=listing_id, organization_id=organization_id)
    return Response(
        ListingAvailabilitySerializer(
            listing.availability.all(),
            many=True,
        ).data
    )


@api_view(["POST"])
@permission_classes([IsOrganizationContentManager])
def create_availability(request, organization_id, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id, organization_id=organization_id)
    serializer = ListingAvailabilitySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    availability = serializer.save(listing=listing)
    return Response(
        ListingAvailabilitySerializer(availability).data,
        status=status.HTTP_201_CREATED,
    )


@api_view(["PATCH"])
@permission_classes([IsOrganizationContentManager])
def update_availability_start_time(request, organization_id, listing_id, availability_id):
    availability = get_object_or_404(
        ListingAvailability,
        pk=availability_id,
        listing_id=listing_id,
        listing__organization_id=organization_id,
    )
    serializer = ListingAvailabilityStartTimeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    availability.start_time = serializer.validated_data["start_time"]
    availability.save(update_fields=["start_time"])
    return Response(ListingAvailabilitySerializer(availability).data)
