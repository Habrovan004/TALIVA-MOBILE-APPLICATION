from datetime import datetime, time, timedelta
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.db import connection
from django.db.models import Sum
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import UserProfile
from bookings.models import Booking
from bookings.services import (
    BookingConflict,
    BookingUnavailable,
    create_booking_request,
    expire_pending_bookings,
    transition_booking,
)
from marketplace.models import (
    Listing,
    ListingAvailability,
    ListingCategory,
    ListingDestination,
)
from operators.models import (
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BookingApiBase(TestCase):
    def setUp(self):
        self.customer = self.create_user("customer@example.com", UserProfile.Role.CUSTOMER)
        self.other_customer = self.create_user("other@example.com", UserProfile.Role.CUSTOMER)
        self.operator = self.create_user("operator@example.com", UserProfile.Role.OPERATOR)
        self.outsider = self.create_user("outsider@example.com", UserProfile.Role.OPERATOR)

        self.organization = OperatorOrganization.objects.create(
            legal_name="Safari Booking Limited",
            trading_name="Safari Booking",
            email="safari@example.com",
            phone="+255700000001",
            region="Arusha",
            address="Arusha",
            status=OperatorOrganization.Status.ACTIVE,
        )
        OperatorVerification.objects.create(
            organization=self.organization,
            status=OperatorVerification.Status.APPROVED,
        )
        self.membership = OperatorMembership.objects.create(
            organization=self.organization,
            user=self.operator,
            role=OperatorMembership.Role.STAFF,
        )
        self.category = ListingCategory.objects.create(name="Safari", slug="safari-bookings")
        self.destination = ListingDestination.objects.create(name="Arusha", region="Arusha")
        self.listing = Listing.objects.create(
            organization=self.organization,
            category=self.category,
            title="Arusha Safari",
            description="Booking API test listing.",
            price="250000.00",
            currency="TZS",
            duration_hours=8,
            capacity=6,
            status=Listing.Status.PUBLISHED,
        )
        future = timezone.localdate() + timedelta(days=30)
        self.availability = ListingAvailability.objects.create(
            listing=self.listing,
            start_date=future,
            start_time=time(hour=10),
            end_date=future + timedelta(days=2),
            available_capacity=6,
        )
        self.client = APIClient()

    def create_user(self, email, role):
        user = User.objects.create_user(
            username=email, email=email, password="Strong-test-pass-123!"
        )
        UserProfile.objects.create(user=user, role=role, email_verified=True)
        return user

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def payload(self, *, count=2, listing_id=None, availability_id=None):
        return {
            "listing_id": listing_id or self.listing.pk,
            "availability_id": availability_id or self.availability.pk,
            "participant_count": count,
            "participants": [
                {"full_name": f"Traveler {index + 1}", "email": "", "phone": ""}
                for index in range(count)
            ],
        }

    def create_booking(self, user=None, *, count=2):
        self.authenticate(user or self.customer)
        response = self.client.post("/api/v1/bookings/", self.payload(count=count), format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.availability.refresh_from_db()
        return response.json()

    def create_accepted_booking(self):
        booking = self.create_booking()
        self.authenticate(self.operator)
        response = self.client.post(
            f"/api/v1/operators/organizations/{self.organization.pk}/bookings/"
            f"{booking['id']}/accept/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.authenticate(self.customer)
        return booking

    def tour_start(self):
        local = datetime.combine(self.availability.start_date, self.availability.start_time)
        return local.replace(tzinfo=ZoneInfo("Africa/Dar_es_Salaam"))


class CustomerBookingApiTests(BookingApiBase):
    def test_create_booking_reserves_capacity_and_snapshots_price(self):
        self.authenticate(self.customer)
        response = self.client.post(
            "/api/v1/bookings/",
            self.payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["status"], Booking.Status.PENDING)
        self.assertEqual(response.json()["payment_status"], Booking.PaymentStatus.NOT_REQUIRED)
        self.assertEqual(response.json()["price_snapshot"], "250000.00")
        self.assertTrue(response.json()["expires_at"])
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)
        self.assertEqual(self.availability.total_capacity, 6)
        self.assertEqual(response.json()["customer_id"], self.customer.pk)

    def test_unauthenticated_customer_booking_is_rejected(self):
        response = self.client.post("/api/v1/bookings/", self.payload(), format="json")
        self.assertIn(response.status_code, (401, 403))

    def test_non_customer_cannot_create_customer_booking(self):
        self.authenticate(self.operator)
        response = self.client.post("/api/v1/bookings/", self.payload(), format="json")
        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_view_another_customers_booking(self):
        booking = self.create_booking()
        self.authenticate(self.other_customer)
        response = self.client.get(f"/api/v1/bookings/{booking['id']}/")
        self.assertEqual(response.status_code, 404)

    def test_invalid_listing_and_availability_are_rejected(self):
        self.authenticate(self.customer)
        missing_listing = self.client.post(
            "/api/v1/bookings/", self.payload(listing_id=99999), format="json"
        )
        wrong_availability = self.client.post(
            "/api/v1/bookings/",
            self.payload(availability_id=99999),
            format="json",
        )
        self.assertEqual(missing_listing.status_code, 409)
        self.assertEqual(wrong_availability.status_code, 409)

    def test_insufficient_capacity_is_rejected(self):
        self.authenticate(self.customer)
        response = self.client.post("/api/v1/bookings/", self.payload(count=7), format="json")
        self.assertEqual(response.status_code, 409)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)
        self.assertEqual(Booking.objects.count(), 0)

    def test_multiple_bookings_never_exceed_total_capacity(self):
        first = self.create_booking(count=4)
        self.assertEqual(first["status"], Booking.Status.PENDING)
        second = self.create_booking(count=2)
        self.assertEqual(second["status"], Booking.Status.PENDING)

        self.authenticate(self.other_customer)
        response = self.client.post(
            "/api/v1/bookings/",
            self.payload(count=1),
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 0)
        self.assertLessEqual(
            sum(booking.participant_count for booking in Booking.objects.all()),
            self.availability.total_capacity,
        )

    def test_participant_count_must_match_participant_details(self):
        self.authenticate(self.customer)
        payload = self.payload(count=2)
        payload["participants"].pop()
        response = self.client.post("/api/v1/bookings/", payload, format="json")
        self.assertEqual(response.status_code, 400)

    def test_client_cannot_supply_status_price_or_customer(self):
        self.authenticate(self.customer)
        payload = self.payload()
        payload.update(
            {"customer": self.other_customer.pk, "status": "accepted", "price_snapshot": 1}
        )
        response = self.client.post("/api/v1/bookings/", payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Booking.objects.count(), 0)

    def test_customer_can_cancel_and_capacity_is_released_once(self):
        booking = self.create_booking()
        response = self.client.post(
            f"/api/v1/bookings/{booking['id']}/cancel/",
            {"reason": "Plans changed"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], Booking.Status.CANCELLED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

        repeated = self.client.post(f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json")
        self.assertEqual(repeated.status_code, 409)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

    def test_accepted_customer_cancellation_releases_reservation(self):
        booking = self.create_accepted_booking()
        cancelled = self.client.post(f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json")
        self.assertEqual(cancelled.status_code, 200, cancelled.content)
        self.assertEqual(cancelled.json()["status"], Booking.Status.CANCELLED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

        repeated = self.client.post(f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json")
        self.assertEqual(repeated.status_code, 409)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

    def test_accepted_booking_can_be_cancelled_exactly_48_hours_before_tour(self):
        booking = self.create_accepted_booking()
        now = self.tour_start() - timedelta(hours=48)
        with patch("bookings.services.timezone.now", return_value=now):
            response = self.client.post(
                f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], Booking.Status.CANCELLED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

    def test_accepted_booking_can_be_cancelled_more_than_48_hours_before_tour(self):
        booking = self.create_accepted_booking()
        now = self.tour_start() - timedelta(hours=49)
        with patch("bookings.services.timezone.now", return_value=now):
            response = self.client.post(
                f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.content)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

    def test_accepted_booking_cancellation_47_hours_before_tour_conflicts(self):
        booking = self.create_accepted_booking()
        now = self.tour_start() - timedelta(hours=47)
        with patch("bookings.services.timezone.now", return_value=now):
            response = self.client.post(
                f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json"
            )
        self.assertEqual(response.status_code, 409)
        self.assertIn("48 hours", response.json()["message"])
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)
        self.assertEqual(Booking.objects.get(pk=booking["id"]).status, Booking.Status.ACCEPTED)

    def test_accepted_booking_cancellation_after_tour_start_conflicts(self):
        booking = self.create_accepted_booking()
        now = self.tour_start() + timedelta(minutes=1)
        with patch("bookings.services.timezone.now", return_value=now):
            response = self.client.post(
                f"/api/v1/bookings/{booking['id']}/cancel/", {}, format="json"
            )
        self.assertEqual(response.status_code, 409)
        self.assertIn("tour has started", response.json()["message"])
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)

    def test_unpublished_listing_and_unverified_operator_are_not_bookable(self):
        self.authenticate(self.customer)
        self.listing.status = Listing.Status.PAUSED
        self.listing.save(update_fields=["status"])
        paused = self.client.post("/api/v1/bookings/", self.payload(), format="json")
        self.assertEqual(paused.status_code, 409)

        self.listing.status = Listing.Status.PUBLISHED
        self.listing.save(update_fields=["status"])
        OperatorVerification.objects.filter(organization=self.organization).update(
            status=OperatorVerification.Status.SUSPENDED
        )
        unverified = self.client.post("/api/v1/bookings/", self.payload(), format="json")
        self.assertEqual(unverified.status_code, 409)

    def test_suspended_organization_cannot_receive_new_bookings(self):
        self.organization.status = OperatorOrganization.Status.SUSPENDED
        self.organization.save(update_fields=["status"])
        self.authenticate(self.customer)
        response = self.client.post("/api/v1/bookings/", self.payload(), format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Booking.objects.count(), 0)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

    def test_customer_booking_list_contains_only_own_bookings(self):
        self.create_booking(user=self.customer)
        self.create_booking(user=self.other_customer)
        self.authenticate(self.customer)
        response = self.client.get("/api/v1/bookings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)


class OperatorBookingApiTests(BookingApiBase):
    def test_operator_can_list_accept_reject_and_complete_bookings(self):
        first = self.create_booking()
        self.authenticate(self.operator)
        base = f"/api/v1/operators/organizations/{self.organization.pk}/bookings/"

        listing = self.client.get(base)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["count"], 1)

        accepted = self.client.post(f"{base}{first['id']}/accept/", {}, format="json")
        self.assertEqual(accepted.status_code, 200, accepted.content)
        self.assertEqual(accepted.json()["status"], Booking.Status.ACCEPTED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)

        completed = self.client.post(f"{base}{first['id']}/complete/", {}, format="json")
        self.assertEqual(completed.status_code, 200, completed.content)
        self.assertEqual(completed.json()["status"], Booking.Status.COMPLETED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)

        second = self.create_booking()
        self.authenticate(self.operator)
        rejected = self.client.post(f"{base}{second['id']}/reject/", {}, format="json")
        self.assertEqual(rejected.status_code, 200, rejected.content)
        self.assertEqual(rejected.json()["status"], Booking.Status.REJECTED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)

    def test_customer_and_nonmembers_cannot_manage_operator_bookings(self):
        OperatorMembership.objects.create(
            organization=self.organization,
            user=self.customer,
            role=OperatorMembership.Role.STAFF,
        )
        self.authenticate(self.customer)
        path = f"/api/v1/operators/organizations/{self.organization.pk}/bookings/"
        self.assertEqual(self.client.get(path).status_code, 403)

        self.authenticate(self.outsider)
        self.assertEqual(self.client.get(path).status_code, 403)

    def test_suspended_members_can_read_bookings_but_cannot_transition_them(self):
        booking = self.create_booking()
        self.organization.status = OperatorOrganization.Status.SUSPENDED
        self.organization.save(update_fields=["status"])
        self.authenticate(self.operator)
        base = f"/api/v1/operators/organizations/{self.organization.pk}/bookings/"

        self.assertEqual(self.client.get(base).status_code, 200)
        self.assertEqual(self.client.get(f"{base}{booking['id']}/").status_code, 200)
        self.assertEqual(
            self.client.post(f"{base}{booking['id']}/accept/", {}, format="json").status_code,
            403,
        )
        self.assertEqual(
            self.client.post(f"{base}{booking['id']}/reject/", {}, format="json").status_code,
            403,
        )
        self.assertEqual(
            self.client.post(f"{base}{booking['id']}/complete/", {}, format="json").status_code,
            403,
        )
        booking_obj = Booking.objects.get(pk=booking["id"])
        self.assertEqual(booking_obj.status, Booking.Status.PENDING)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 4)

    def test_suspended_members_cannot_modify_listings_or_availability(self):
        self.membership.role = OperatorMembership.Role.MANAGER
        self.membership.save(update_fields=["role"])
        self.organization.status = OperatorOrganization.Status.SUSPENDED
        self.organization.save(update_fields=["status"])
        self.authenticate(self.operator)
        listing_path = (
            f"/api/v1/marketplace/organizations/{self.organization.pk}/listings/{self.listing.pk}/"
        )
        self.assertEqual(
            self.client.patch(listing_path, {"status": "published"}, format="json").status_code,
            403,
        )
        create_listing_path = f"/api/v1/marketplace/organizations/{self.organization.pk}/listings/"
        self.assertEqual(
            self.client.post(
                create_listing_path,
                {
                    "category": self.category.pk,
                    "destinations": [self.destination.pk],
                    "title": "New tour",
                    "description": "A new tour.",
                    "price": "100000.00",
                    "currency": "TZS",
                    "duration_hours": 4,
                    "capacity": 4,
                    "status": "published",
                },
                format="json",
            ).status_code,
            403,
        )
        availability_create = (
            f"/api/v1/marketplace/organizations/{self.organization.pk}/"
            f"listings/{self.listing.pk}/availability/create/"
        )
        self.assertEqual(
            self.client.post(
                availability_create,
                {
                    "start_date": str(timezone.localdate() + timedelta(days=50)),
                    "start_time": "10:00:00",
                    "end_date": str(timezone.localdate() + timedelta(days=50)),
                    "available_capacity": 2,
                },
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/v1/marketplace/listings/").json(),
            [],
        )
        availability_update = (
            f"/api/v1/marketplace/organizations/{self.organization.pk}/"
            f"listings/{self.listing.pk}/availability/{self.availability.pk}/"
        )
        self.assertEqual(
            self.client.patch(
                availability_update, {"start_time": "11:00:00"}, format="json"
            ).status_code,
            403,
        )
        membership_path = f"/api/v1/operators/organizations/{self.organization.pk}/memberships/"
        self.assertEqual(
            self.client.post(
                membership_path,
                {"user": self.outsider.pk, "role": "staff", "is_active": True},
                format="json",
            ).status_code,
            403,
        )

    def test_administrators_can_manage_bookings_for_suspended_organizations(self):
        booking = self.create_booking()
        self.organization.status = OperatorOrganization.Status.SUSPENDED
        self.organization.save(update_fields=["status"])
        admin = self.create_user("phase41-admin@example.com", UserProfile.Role.ADMIN)
        self.authenticate(admin)
        base = f"/api/v1/operators/organizations/{self.organization.pk}/bookings/"

        self.assertEqual(self.client.get(base).status_code, 200)
        self.assertEqual(self.client.get(f"{base}{booking['id']}/").status_code, 200)
        accepted = self.client.post(f"{base}{booking['id']}/accept/", {}, format="json")
        self.assertEqual(accepted.status_code, 200, accepted.content)
        completed = self.client.post(f"{base}{booking['id']}/complete/", {}, format="json")
        self.assertEqual(completed.status_code, 200, completed.content)

    def test_operator_cannot_access_another_organizations_booking(self):
        booking = self.create_booking()
        other_org = OperatorOrganization.objects.create(
            legal_name="Other Tours Limited",
            trading_name="Other Tours",
            email="other-tours@example.com",
            phone="+255700000002",
            region="Arusha",
            address="Arusha",
        )
        OperatorMembership.objects.create(
            organization=other_org,
            user=self.outsider,
            role=OperatorMembership.Role.STAFF,
        )
        self.authenticate(self.outsider)
        response = self.client.get(
            f"/api/v1/operators/organizations/{other_org.pk}/bookings/{booking['id']}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_invalid_operator_transition_does_not_release_twice(self):
        booking = self.create_booking()
        self.authenticate(self.operator)
        base = f"/api/v1/operators/organizations/{self.organization.pk}/bookings/{booking['id']}"
        rejected = self.client.post(f"{base}/reject/", {}, format="json")
        self.assertEqual(rejected.status_code, 200)
        again = self.client.post(f"{base}/reject/", {}, format="json")
        self.assertEqual(again.status_code, 409)
        complete_pending = self.client.post(f"{base}/complete/", {}, format="json")
        self.assertEqual(complete_pending.status_code, 409)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)


class BookingExpiryTests(BookingApiBase):
    def test_expiry_releases_capacity_once_and_expired_booking_cannot_be_accepted(self):
        booking_data = self.create_booking()
        booking = Booking.objects.get(pk=booking_data["id"])
        booking.expires_at = timezone.now() - timedelta(seconds=1)
        booking.save(update_fields=["expires_at"])

        self.assertEqual(expire_pending_bookings(), 1)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)
        self.assertEqual(expire_pending_bookings(), 0)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)

        self.authenticate(self.operator)
        response = self.client.post(
            f"/api/v1/operators/organizations/{self.organization.pk}/bookings/{booking.pk}/accept/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.EXPIRED)

    def test_expired_request_is_expired_during_operator_accept_attempt(self):
        booking_data = self.create_booking()
        booking = Booking.objects.get(pk=booking_data["id"])
        booking.expires_at = timezone.now() - timedelta(seconds=1)
        booking.save(update_fields=["expires_at"])
        self.authenticate(self.operator)

        response = self.client.post(
            f"/api/v1/operators/organizations/{self.organization.pk}/bookings/{booking.pk}/accept/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.EXPIRED)
        self.availability.refresh_from_db()
        self.assertEqual(self.availability.available_capacity, 6)


@skipUnless(
    connection.vendor == "postgresql",
    "PostgreSQL row-locking concurrency test; SQLite does not verify select_for_update.",
)
@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BookingPostgresConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        from concurrent.futures import ThreadPoolExecutor

        self.ThreadPoolExecutor = ThreadPoolExecutor
        self.customer1 = User.objects.create_user(username="concurrent-one", password="x")
        UserProfile.objects.create(user=self.customer1, role=UserProfile.Role.CUSTOMER)
        self.customer2 = User.objects.create_user(username="concurrent-two", password="x")
        UserProfile.objects.create(user=self.customer2, role=UserProfile.Role.CUSTOMER)
        self.operator = User.objects.create_user(username="concurrent-operator", password="x")
        UserProfile.objects.create(user=self.operator, role=UserProfile.Role.OPERATOR)
        organization = OperatorOrganization.objects.create(
            legal_name="Concurrent Tours",
            trading_name="Concurrent Tours",
            email="concurrent@example.com",
            phone="+255700000003",
            region="Arusha",
            address="Arusha",
            status=OperatorOrganization.Status.ACTIVE,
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
        category = ListingCategory.objects.create(
            name="Concurrent Safari", slug="concurrent-safari"
        )
        listing = Listing.objects.create(
            organization=organization,
            category=category,
            title="Concurrent Safari",
            description="Concurrency test.",
            price="100000.00",
            currency="TZS",
            duration_hours=8,
            capacity=3,
            status=Listing.Status.PUBLISHED,
        )
        date = timezone.localdate() + timedelta(days=40)
        self.availability = ListingAvailability.objects.create(
            listing=listing,
            start_date=date,
            start_time=time(hour=10),
            end_date=date,
            available_capacity=3,
        )

    def test_concurrent_requests_cannot_exceed_availability_capacity(self):
        from concurrent.futures import as_completed

        from django.db import close_old_connections, connections

        participants = [{"full_name": "Traveler"}, {"full_name": "Traveler Two"}]
        start_barrier = Barrier(2)

        def attempt(customer):
            close_old_connections()
            try:
                start_barrier.wait(timeout=10)
                return create_booking_request(
                    customer=customer,
                    listing_id=self.availability.listing_id,
                    availability_id=self.availability.pk,
                    participant_count=2,
                    participants=participants,
                )
            except BookingUnavailable as exc:
                return exc
            finally:
                connections.close_all()

        with self.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(attempt, user) for user in (self.customer1, self.customer2)]
            outcomes = [future.result() for future in as_completed(futures)]

        self.availability.refresh_from_db()
        self.assertEqual(sum(isinstance(item, Booking) for item in outcomes), 1)
        self.assertEqual(self.availability.available_capacity, 1)
        self.assertEqual(
            Booking.objects.filter(status=Booking.Status.PENDING).aggregate(
                total=Sum("participant_count")
            )["total"],
            2,
        )

    def test_concurrent_duplicate_cancellations_release_capacity_once(self):
        from concurrent.futures import as_completed

        from django.db import close_old_connections, connections

        booking = create_booking_request(
            customer=self.customer1,
            listing_id=self.availability.listing_id,
            availability_id=self.availability.pk,
            participant_count=2,
            participants=[{"full_name": "Traveler"}, {"full_name": "Traveler Two"}],
        )
        transition_booking(booking.pk, Booking.Status.ACCEPTED, self.operator)
        start_barrier = Barrier(2)

        def cancel():
            close_old_connections()
            try:
                start_barrier.wait(timeout=10)
                return transition_booking(booking.pk, Booking.Status.CANCELLED, self.customer1)
            except BookingConflict as exc:
                return exc
            finally:
                connections.close_all()

        with self.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(cancel) for _ in range(2)]
            outcomes = [future.result() for future in as_completed(futures)]

        self.availability.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual(sum(isinstance(item, Booking) for item in outcomes), 1)
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(self.availability.available_capacity, 3)
        self.assertEqual(booking.status_history.count(), 3)
