from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from bookings.models import Booking

from .permissions import IsBookingOrganizationMember, IsCustomer
from .serializers import BookingCreateSerializer, BookingReasonSerializer, BookingSerializer
from .services import create_booking_request, transition_booking


def _booking_queryset():
    return (
        Booking.objects.select_related("listing", "availability")
        .prefetch_related("participants", "status_history")
        .order_by("-created_at")
    )


def _paginated_response(request, queryset):
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(queryset, request)
    serializer = BookingSerializer(page, many=True)
    return paginator.get_paginated_response(serializer.data)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated, IsCustomer])
def customer_bookings(request):
    if request.method == "POST":
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = create_booking_request(customer=request.user, **serializer.validated_data)
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)

    queryset = _booking_queryset().filter(customer=request.user)
    return _paginated_response(request, queryset)


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsCustomer])
def customer_booking_detail(request, booking_id):
    booking = get_object_or_404(_booking_queryset(), pk=booking_id, customer=request.user)
    return Response(BookingSerializer(booking).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsCustomer])
def cancel_customer_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, customer=request.user)
    serializer = BookingReasonSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    updated = transition_booking(
        booking.pk,
        Booking.Status.CANCELLED,
        request.user,
        serializer.validated_data.get("reason", "Customer cancelled the booking."),
    )
    updated = _booking_queryset().get(pk=updated.pk)
    return Response(BookingSerializer(updated).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsBookingOrganizationMember])
def organization_bookings(request, organization_id):
    queryset = _booking_queryset().filter(listing__organization_id=organization_id)
    return _paginated_response(request, queryset)


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsBookingOrganizationMember])
def organization_booking_detail(request, organization_id, booking_id):
    booking = get_object_or_404(
        _booking_queryset(),
        pk=booking_id,
        listing__organization_id=organization_id,
    )
    return Response(BookingSerializer(booking).data)


def _operator_transition(request, organization_id, booking_id, target_status):
    booking = get_object_or_404(
        Booking.objects.filter(listing__organization_id=organization_id),
        pk=booking_id,
    )
    serializer = BookingReasonSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    updated = transition_booking(
        booking.pk,
        target_status,
        request.user,
        serializer.validated_data.get("reason", ""),
    )
    updated = _booking_queryset().get(pk=updated.pk)
    return Response(BookingSerializer(updated).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsBookingOrganizationMember])
def accept_organization_booking(request, organization_id, booking_id):
    return _operator_transition(request, organization_id, booking_id, Booking.Status.ACCEPTED)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsBookingOrganizationMember])
def reject_organization_booking(request, organization_id, booking_id):
    return _operator_transition(request, organization_id, booking_id, Booking.Status.REJECTED)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsBookingOrganizationMember])
def complete_organization_booking(request, organization_id, booking_id):
    return _operator_transition(request, organization_id, booking_id, Booking.Status.COMPLETED)
