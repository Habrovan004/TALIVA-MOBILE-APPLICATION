from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import UserProfile
from marketplace.models import Listing, ListingAvailability, ListingCategory, ListingDestination
from operators.models import (
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)

from ..models import Booking


class BookingModelTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username="booking-customer@example.com",
            email="booking-customer@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=self.customer, role=UserProfile.Role.CUSTOMER)
        self.operator = User.objects.create_user(
            username="booking-operator@example.com",
            email="booking-operator@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=self.operator, role=UserProfile.Role.OPERATOR)
        organization = OperatorOrganization.objects.create(
            legal_name="Booking Tours Limited",
            trading_name="Booking Tours",
            email="booking-tours@example.com",
            phone="+255700000007",
            region="Arusha",
            address="Arusha",
        )
        OperatorMembership.objects.create(
            organization=organization,
            user=self.operator,
            role=OperatorMembership.Role.OWNER,
        )
        OperatorVerification.objects.create(
            organization=organization,
            status=OperatorVerification.Status.APPROVED,
        )
        category = ListingCategory.objects.create(name="Booking Safari", slug="booking-safari")
        destination = ListingDestination.objects.create(name="Arusha", region="Arusha")
        self.listing = Listing.objects.create(
            organization=organization,
            category=category,
            title="Booking Safari",
            description="Booking test listing.",
            price=Decimal("250000.00"),
            currency="TZS",
            duration_hours=8,
            capacity=6,
            status=Listing.Status.PUBLISHED,
        )
        self.listing.destinations.add(destination)
        self.availability = ListingAvailability.objects.create(
            listing=self.listing,
            start_date="2026-12-01",
            end_date="2026-12-05",
            available_capacity=6,
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            listing=self.listing,
            availability=self.availability,
            participant_count=2,
            price_snapshot=self.listing.price,
            currency="TZS",
        )
        self.availability.available_capacity = 4
        self.availability.save(update_fields=["available_capacity"])

    def test_valid_transitions_create_immutable_history(self):
        self.booking.transition_to(Booking.Status.ACCEPTED, self.operator, "Operator accepted.")
        self.booking.transition_to(Booking.Status.COMPLETED, self.operator, "Trip completed.")

        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)
        self.assertEqual(self.booking.status_history.count(), 2)

    def test_invalid_transition_is_rejected(self):
        self.booking.transition_to(Booking.Status.REJECTED, self.operator)

        with self.assertRaises(ValidationError):
            self.booking.transition_to(Booking.Status.ACCEPTED, self.operator)

    def test_history_cannot_be_edited_or_deleted(self):
        self.booking.transition_to(Booking.Status.ACCEPTED, self.operator)
        history = self.booking.status_history.first()

        with self.assertRaises(RuntimeError):
            history.save()
        with self.assertRaises(RuntimeError):
            history.delete()
        with self.assertRaises(RuntimeError):
            type(history).objects.filter(pk=history.pk).update(reason="altered")
        with self.assertRaises(RuntimeError):
            type(history).objects.filter(pk=history.pk).delete()

    def test_payment_status_is_separate_from_booking_status(self):
        self.assertEqual(self.booking.status, Booking.Status.PENDING)
        self.assertEqual(self.booking.payment_status, Booking.PaymentStatus.NOT_REQUIRED)
