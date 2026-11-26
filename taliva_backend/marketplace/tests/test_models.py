from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from marketplace.models import (
    Listing,
    ListingAvailability,
    ListingCategory,
    ListingDestination,
)
from operators.models import OperatorOrganization, OperatorVerification


class MarketplaceModelTests(TestCase):
    def setUp(self):
        self.organization = OperatorOrganization.objects.create(
            legal_name="Marketplace Tours Limited",
            trading_name="Marketplace Tours",
            email="marketplace@example.com",
            phone="+255700000005",
            country="Tanzania",
            region="Arusha",
            address="Arusha",
        )
        OperatorVerification.objects.create(organization=self.organization)
        self.category = ListingCategory.objects.create(name="Safari", slug="safari")
        self.destination = ListingDestination.objects.create(
            name="Arusha",
            region="Arusha",
            country="Tanzania",
        )

    def listing(self, status=Listing.Status.DRAFT):
        listing = Listing(
            organization=self.organization,
            category=self.category,
            title="Test Safari",
            description="A test listing.",
            price=Decimal("150000.00"),
            currency="TZS",
            duration_hours=8,
            capacity=6,
            status=status,
        )
        listing.save()
        listing.destinations.add(self.destination)
        return listing

    def test_draft_listing_can_be_created(self):
        listing = self.listing()
        self.assertEqual(listing.status, Listing.Status.DRAFT)
        self.assertEqual(listing.price, Decimal("150000.00"))

    def test_unverified_organization_cannot_publish(self):
        with self.assertRaises(ValidationError):
            self.listing(Listing.Status.PUBLISHED)

    def test_verified_organization_can_publish(self):
        self.organization.verification.status = OperatorVerification.Status.APPROVED
        self.organization.verification.save(update_fields=["status"])

        listing = self.listing(Listing.Status.PUBLISHED)
        self.assertEqual(listing.status, Listing.Status.PUBLISHED)

    def test_availability_rejects_invalid_date_range(self):
        listing = self.listing()

        with self.assertRaises(ValidationError):
            ListingAvailability.objects.create(
                listing=listing,
                start_date=date(2026, 12, 10),
                end_date=date(2026, 12, 1),
                available_capacity=2,
            )

    def test_availability_cannot_exceed_listing_capacity(self):
        listing = self.listing()

        with self.assertRaises(ValidationError):
            ListingAvailability.objects.create(
                listing=listing,
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 10),
                available_capacity=7,
            )

    def test_listing_capacity_cannot_be_reduced_below_availability_total(self):
        listing = self.listing()
        ListingAvailability.objects.create(
            listing=listing,
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 10),
            available_capacity=6,
        )
        listing.capacity = 5

        with self.assertRaises(ValidationError):
            listing.save()

        listing.refresh_from_db()
        self.assertEqual(listing.capacity, 6)
