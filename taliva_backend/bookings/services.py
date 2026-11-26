from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied

from accounts.models import UserProfile
from marketplace.models import Listing, ListingAvailability
from operators.models import OperatorMembership, OperatorOrganization, OperatorVerification

from .models import Booking, BookingParticipant, BookingStatusHistory


class BookingConflict(APIException):
    status_code = 409
    default_code = "booking_conflict"
    default_detail = "The booking cannot be completed in its current state."


class BookingUnavailable(APIException):
    status_code = 409
    default_code = "booking_unavailable"
    default_detail = "The requested availability is no longer bookable."


class BookingExpired(APIException):
    status_code = 409
    default_code = "booking_expired"
    default_detail = "The pending booking request has expired."


class BookingOrganizationSuspended(PermissionDenied):
    default_code = "operator_organization_suspended"
    default_detail = "This operator organization is suspended and cannot change bookings."


def _record_transition(booking, new_status, actor, reason):
    previous_status = booking.status
    booking.status = new_status
    booking.save(update_fields=["status", "updated_at"])
    BookingStatusHistory.objects.create(
        booking=booking,
        previous_status=previous_status,
        new_status=new_status,
        actor=actor,
        reason=reason,
    )


def _release_capacity(availability, participant_count):
    updated = ListingAvailability.objects.filter(
        pk=availability.pk,
        available_capacity__lte=F("total_capacity") - participant_count,
    ).update(available_capacity=F("available_capacity") + participant_count)
    if updated != 1:
        raise RuntimeError("Booking reservation would exceed availability total capacity.")


def _is_admin(user):
    profile = getattr(user, "profile", None)
    return bool(
        user and (user.is_superuser or (profile and profile.role == UserProfile.Role.ADMIN))
    )


def _authorize_transition(*, actor, booking, organization, new_status):
    if actor is None:
        if new_status == Booking.Status.EXPIRED:
            return
        raise PermissionDenied("Only the expiry process may perform system transitions.")

    if _is_admin(actor):
        return

    profile = getattr(actor, "profile", None)
    if actor.pk == booking.customer_id:
        if not profile or profile.role != UserProfile.Role.CUSTOMER:
            raise PermissionDenied("Only the booking's customer may cancel it.")
        if new_status != Booking.Status.CANCELLED:
            raise PermissionDenied("Customers may only cancel their own bookings.")
        return

    if new_status not in {
        Booking.Status.ACCEPTED,
        Booking.Status.REJECTED,
        Booking.Status.COMPLETED,
    }:
        raise PermissionDenied("Operator members cannot perform this booking transition.")

    membership = (
        OperatorMembership.objects.select_for_update()
        .filter(
            organization=organization,
            user=actor,
            is_active=True,
        )
        .first()
    )
    if not profile or profile.role == UserProfile.Role.CUSTOMER or membership is None:
        raise PermissionDenied("You are not an active member of this booking's organization.")
    if organization.status == OperatorOrganization.Status.SUSPENDED:
        raise BookingOrganizationSuspended()


def _validate_cancellation_deadline(booking, availability, now):
    if availability.start_time is None:
        raise BookingConflict(
            "The tour start time is not configured. Contact the operator before cancelling."
        )
    tour_start = _tour_start_at(availability)
    if now >= tour_start:
        raise BookingConflict("Cancellation is not allowed once the tour has started.")
    if booking.status == Booking.Status.ACCEPTED and now > tour_start - timedelta(hours=48):
        raise BookingConflict(
            "Accepted bookings may only be cancelled at least 48 hours before the tour."
        )


def _tour_start_at(availability):
    return timezone.make_aware(
        datetime.combine(availability.start_date, availability.start_time),
        timezone.get_default_timezone(),
    )


@transaction.atomic
def create_booking_request(
    *, customer, listing_id, availability_id, participant_count, participants
):
    profile = getattr(customer, "profile", None)
    if not customer.is_active or not profile or profile.role != UserProfile.Role.CUSTOMER:
        raise PermissionDenied("Only active customer accounts can create bookings.")

    availability = (
        ListingAvailability.objects.select_for_update()
        .filter(pk=availability_id, listing_id=listing_id)
        .first()
    )
    if availability is None:
        raise BookingUnavailable("The selected availability does not belong to that listing.")

    listing = Listing.objects.select_for_update().filter(pk=listing_id).first()
    if (
        listing is None
        or listing.status != Listing.Status.PUBLISHED
        or listing.currency.upper() != "TZS"
    ):
        raise BookingUnavailable("The selected listing is not currently bookable.")

    organization = OperatorOrganization.objects.select_for_update().get(pk=listing.organization_id)
    if organization.status != OperatorOrganization.Status.ACTIVE:
        raise BookingUnavailable("The listing's operator organization is not active.")
    if availability.total_capacity > listing.capacity:
        raise BookingUnavailable(
            "The listing capacity is lower than this availability period's limit."
        )

    verified = (
        OperatorVerification.objects.select_for_update()
        .filter(
            organization_id=listing.organization_id,
            status=OperatorVerification.Status.APPROVED,
        )
        .first()
    )
    if verified is None:
        raise BookingUnavailable("The listing's operator is not verified.")

    if availability.start_time is None:
        raise BookingUnavailable("The selected availability has no configured tour start time.")
    now = timezone.now()
    if _tour_start_at(availability) <= now:
        raise BookingUnavailable("The selected tour has already started.")
    if availability.end_date < timezone.localdate():
        raise BookingUnavailable("The selected availability period has already started or ended.")
    if availability.end_date < availability.start_date:
        raise BookingUnavailable("The selected availability period is invalid.")
    if participant_count > availability.available_capacity:
        raise BookingUnavailable("There is not enough remaining capacity for this request.")

    expiry_hours = settings.BOOKING_PENDING_EXPIRY_HOURS
    if expiry_hours <= 0:
        raise RuntimeError("BOOKING_PENDING_EXPIRY_HOURS must be greater than zero.")

    booking = Booking.objects.create(
        customer=customer,
        listing=listing,
        availability=availability,
        participant_count=participant_count,
        price_snapshot=listing.price,
        currency="TZS",
        status=Booking.Status.PENDING,
        payment_status=Booking.PaymentStatus.NOT_REQUIRED,
        expires_at=now + timedelta(hours=expiry_hours),
    )
    reserved = ListingAvailability.objects.filter(
        pk=availability.pk,
        available_capacity__gte=participant_count,
    ).update(available_capacity=F("available_capacity") - participant_count)
    if reserved != 1:
        raise BookingUnavailable("There is not enough remaining capacity for this request.")
    BookingParticipant.objects.bulk_create(
        [BookingParticipant(booking=booking, **participant) for participant in participants]
    )
    BookingStatusHistory.objects.create(
        booking=booking,
        previous_status="",
        new_status=Booking.Status.PENDING,
        actor=customer,
        reason="Booking request submitted; capacity reserved.",
    )
    return booking


def transition_booking(booking_id, new_status, actor, reason="", *, now=None):
    if new_status not in {
        Booking.Status.ACCEPTED,
        Booking.Status.REJECTED,
        Booking.Status.EXPIRED,
        Booking.Status.CANCELLED,
        Booking.Status.COMPLETED,
    }:
        raise BookingConflict("That booking transition is not available.")

    availability_id = (
        Booking.objects.filter(pk=booking_id).values_list("availability_id", flat=True).first()
    )
    if availability_id is None:
        raise BookingConflict("Booking not found.")

    expired_during_transition = False
    with transaction.atomic():
        availability = ListingAvailability.objects.select_for_update().get(pk=availability_id)
        booking = Booking.objects.select_for_update().get(pk=booking_id)
        organization_id = Listing.objects.values_list("organization_id", flat=True).get(
            pk=booking.listing_id
        )
        organization = OperatorOrganization.objects.select_for_update().get(pk=organization_id)
        now = now or timezone.now()
        _authorize_transition(
            actor=actor,
            booking=booking,
            organization=organization,
            new_status=new_status,
        )

        if (
            booking.status == Booking.Status.PENDING
            and booking.expires_at is not None
            and booking.expires_at <= now
        ):
            _release_capacity(availability, booking.participant_count)
            _record_transition(
                booking,
                Booking.Status.EXPIRED,
                None,
                "Pending request expired; reserved capacity released.",
            )
            expired_during_transition = True
        elif new_status == Booking.Status.EXPIRED:
            raise BookingConflict("The pending booking has not reached its expiry time.")
        else:
            allowed = {
                Booking.Status.PENDING: {
                    Booking.Status.ACCEPTED,
                    Booking.Status.REJECTED,
                    Booking.Status.CANCELLED,
                },
                Booking.Status.ACCEPTED: {
                    Booking.Status.COMPLETED,
                    Booking.Status.CANCELLED,
                },
            }
            if new_status not in allowed.get(booking.status, set()):
                raise BookingConflict(
                    f"Cannot transition booking from {booking.status} to {new_status}."
                )

            if new_status == Booking.Status.CANCELLED:
                _validate_cancellation_deadline(booking, availability, now)
            if new_status in {Booking.Status.REJECTED, Booking.Status.CANCELLED}:
                _release_capacity(availability, booking.participant_count)
            _record_transition(booking, new_status, actor, reason)

    if expired_during_transition and new_status != Booking.Status.EXPIRED:
        raise BookingExpired(
            "The pending booking request has expired and its capacity was released."
        )
    return booking


def expire_pending_bookings(*, now=None, limit=500):
    now = now or timezone.now()
    booking_ids = list(
        Booking.objects.filter(
            status=Booking.Status.PENDING,
            expires_at__lte=now,
        )
        .order_by("expires_at", "pk")
        .values_list("pk", flat=True)[:limit]
    )
    expired = 0
    for booking_id in booking_ids:
        try:
            transition_booking(
                booking_id,
                Booking.Status.EXPIRED,
                None,
                "Pending request expired; reserved capacity released.",
                now=now,
            )
        except BookingConflict:
            continue
        else:
            expired += 1
    return expired
