from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import UserProfile
from marketplace.models import (
    Listing,
    ListingAvailability,
    ListingCategory,
    ListingDestination,
)
from operators.models import OperatorMembership, OperatorOrganization, OperatorVerification


class MarketplaceApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="manager@example.com",
            email="manager@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(
            user=self.user,
            role=UserProfile.Role.OPERATOR,
            email_verified=True,
        )
        self.organization = OperatorOrganization.objects.create(
            legal_name="API Tours Limited",
            trading_name="API Tours",
            email="api-tours@example.com",
            phone="+255700000006",
            region="Arusha",
            address="Arusha",
            status=OperatorOrganization.Status.ACTIVE,
        )
        OperatorMembership.objects.create(
            organization=self.organization,
            user=self.user,
            role=OperatorMembership.Role.OWNER,
        )
        OperatorVerification.objects.create(organization=self.organization)
        self.category = ListingCategory.objects.create(name="Cultural", slug="cultural")
        self.destination = ListingDestination.objects.create(
            name="Arusha",
            region="Arusha",
        )
        self.payload = {
            "category": self.category.id,
            "destinations": [self.destination.id],
            "title": "Cultural Walk",
            "description": "A guided local experience.",
            "price": "75000.00",
            "currency": "TZS",
            "duration_hours": 4,
            "capacity": 8,
            "status": "draft",
        }

    def test_manager_can_create_draft_listing(self):
        self.client.force_login(self.user)

        response = self.client.post(
            f"/api/v1/marketplace/organizations/{self.organization.id}/listings/",
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], Listing.Status.DRAFT)

    def test_public_listing_feed_hides_drafts(self):
        Listing.objects.create(
            organization=self.organization,
            category=self.category,
            title="Draft listing",
            description="Hidden from public feed.",
            price=Decimal("75000.00"),
            currency="TZS",
            duration_hours=4,
            capacity=8,
            status=Listing.Status.DRAFT,
        )

        response = self.client.get("/api/v1/marketplace/listings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_manager_can_update_availability_start_time(self):
        listing = Listing.objects.create(
            organization=self.organization,
            category=self.category,
            title="Start time update",
            description="Availability time update test.",
            price=Decimal("75000.00"),
            currency="TZS",
            duration_hours=4,
            capacity=8,
            status=Listing.Status.DRAFT,
        )
        start_date = timezone.localdate() + timedelta(days=5)
        availability = ListingAvailability.objects.create(
            listing=listing,
            start_date=start_date,
            start_time=time(hour=10),
            end_date=start_date,
            available_capacity=3,
        )
        self.client.force_login(self.user)

        response = self.client.patch(
            f"/api/v1/marketplace/organizations/{self.organization.pk}/listings/"
            f"{listing.pk}/availability/{availability.pk}/",
            {"start_time": "11:30:00"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["start_time"], "11:30:00")
        availability.refresh_from_db()
        self.assertEqual(availability.start_time, time(hour=11, minute=30))

    def test_non_member_cannot_update_availability_start_time(self):
        listing = Listing.objects.create(
            organization=self.organization,
            category=self.category,
            title="Protected start time",
            description="Availability permission test.",
            price=Decimal("75000.00"),
            currency="TZS",
            duration_hours=4,
            capacity=8,
            status=Listing.Status.DRAFT,
        )
        start_date = timezone.localdate() + timedelta(days=5)
        availability = ListingAvailability.objects.create(
            listing=listing,
            start_date=start_date,
            start_time=time(hour=10),
            end_date=start_date,
            available_capacity=3,
        )
        outsider = User.objects.create_user(
            username="outsider-start-time@example.com",
            email="outsider-start-time@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=outsider, role=UserProfile.Role.OPERATOR)
        self.client.force_login(outsider)

        response = self.client.patch(
            f"/api/v1/marketplace/organizations/{self.organization.pk}/listings/"
            f"{listing.pk}/availability/{availability.pk}/",
            {"start_time": "11:30:00"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        availability.refresh_from_db()
        self.assertEqual(availability.start_time, time(hour=10))

    def test_public_availability_only_shows_remaining_capacity_for_approved_listings(self):
        self.organization.status = OperatorOrganization.Status.ACTIVE
        self.organization.save(update_fields=["status"])
        self.organization.verification.status = OperatorVerification.Status.APPROVED
        self.organization.verification.save(update_fields=["status"])
        listing = Listing.objects.create(
            organization=self.organization,
            category=self.category,
            title="Published cultural walk",
            description="Public availability test.",
            price=Decimal("75000.00"),
            currency="TZS",
            duration_hours=4,
            capacity=8,
            status=Listing.Status.PUBLISHED,
        )
        start_date = timezone.localdate() + timedelta(days=5)
        ListingAvailability.objects.create(
            listing=listing,
            start_date=start_date,
            start_time=time(hour=10),
            end_date=start_date,
            available_capacity=3,
        )

        response = self.client.get(f"/api/v1/marketplace/listings/{listing.pk}/availability/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)
        self.assertEqual(response.json()["results"][0]["available_capacity"], 3)
        self.assertNotIn("total_capacity", response.json()["results"][0])

    def test_unverified_organization_cannot_publish_listing(self):
        self.client.force_login(self.user)
        payload = {**self.payload, "status": "published"}

        response = self.client.post(
            f"/api/v1/marketplace/organizations/{self.organization.id}/listings/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.json())

    def test_non_member_cannot_create_listing(self):
        outsider = User.objects.create_user(
            username="outsider-market@example.com",
            email="outsider-market@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=outsider, role=UserProfile.Role.OPERATOR)
        self.client.force_login(outsider)

        response = self.client.post(
            f"/api/v1/marketplace/organizations/{self.organization.id}/listings/",
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
