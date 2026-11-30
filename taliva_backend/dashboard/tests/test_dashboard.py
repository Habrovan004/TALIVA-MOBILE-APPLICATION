from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import UserProfile
from bookings.models import Booking
from marketplace.models import Listing, ListingAvailability, ListingCategory
from operators.models import (
    OperatorApplication,
    OperatorOrganization,
    OperatorVerification,
)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DashboardAccessTests(TestCase):
    password = "Strong-Taliva-123!"

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def create_user(self, email, role, *, is_staff=False, is_superuser=False):
        user = User.objects.create_user(
            username=email,
            email=email,
            password=self.password,
            is_staff=is_staff or is_superuser,
            is_superuser=is_superuser,
        )
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_anonymous_user_is_redirected_to_dashboard_login(self):
        response = self.client.get(reverse("dashboard:overview"))

        self.assertRedirects(
            response,
            f"{reverse('dashboard:login')}?next=%2Fdashboard%2F",
            fetch_redirect_response=False,
        )

    def test_customer_cannot_sign_in_to_administrator_dashboard(self):
        self.create_user("customer@example.com", UserProfile.Role.CUSTOMER)

        response = self.client.post(
            reverse("dashboard:login"),
            {"username": "customer@example.com", "password": self.password},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "Please enter a correct")

    def test_operator_cannot_sign_in_to_administrator_dashboard(self):
        self.create_user("operator@example.com", UserProfile.Role.OPERATOR)

        response = self.client.post(
            reverse("dashboard:login"),
            {"username": "operator@example.com", "password": self.password},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_ordinary_staff_role_cannot_access_dashboard(self):
        staff = self.create_user("staff@example.com", UserProfile.Role.STAFF, is_staff=True)
        self.client.force_login(staff)

        response = self.client.get(reverse("dashboard:overview"))

        self.assertEqual(response.status_code, 403)

    def test_admin_can_sign_in_access_dashboard_and_sign_out(self):
        self.create_user("admin@example.com", UserProfile.Role.ADMIN, is_staff=True)

        login_response = self.client.post(
            reverse("dashboard:login"),
            {"username": "admin@example.com", "password": self.password},
        )

        self.assertRedirects(login_response, reverse("dashboard:overview"))
        dashboard_response = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(dashboard_response, "Journeys in motion")

        logout_response = self.client.post(reverse("dashboard:logout"))
        self.assertRedirects(logout_response, reverse("dashboard:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post_and_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        login_page = client.get(reverse("dashboard:login"))
        self.assertEqual(login_page.status_code, 200)
        response = client.get(reverse("dashboard:logout"))
        self.assertEqual(response.status_code, 405)

        rejected_login = client.post(
            reverse("dashboard:login"),
            {"username": "admin@example.com", "password": self.password},
        )
        self.assertEqual(rejected_login.status_code, 403)

        response = client.post(reverse("dashboard:logout"))
        self.assertEqual(response.status_code, 403)


class DashboardStatisticsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="stats-admin@example.com",
            email="stats-admin@example.com",
            password="Strong-Taliva-123!",
            is_staff=True,
        )
        UserProfile.objects.create(user=self.admin, role=UserProfile.Role.ADMIN)
        self.client.force_login(self.admin)

    def test_statistics_are_calculated_from_existing_database_records(self):
        customer = User.objects.create_user(
            username="stats-customer@example.com",
            email="stats-customer@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=customer, role=UserProfile.Role.CUSTOMER)

        organization = OperatorOrganization.objects.create(
            legal_name="Savanna Journeys Ltd",
            trading_name="Savanna Journeys",
            email="trips@example.com",
            phone="+255700000001",
            region="Arusha",
            address="Arusha, Tanzania",
            status=OperatorOrganization.Status.ACTIVE,
        )
        OperatorApplication.objects.create(applicant=customer, organization=organization)
        OperatorVerification.objects.create(
            organization=organization,
            status=OperatorVerification.Status.APPROVED,
        )
        category = ListingCategory.objects.create(name="Safari", slug="safari")
        listing = Listing.objects.create(
            organization=organization,
            category=category,
            title="Tarangire day trip",
            description="A day in Tarangire National Park.",
            price="125000.00",
            duration_hours=8,
            capacity=8,
            status=Listing.Status.PUBLISHED,
        )
        availability = ListingAvailability.objects.create(
            listing=listing,
            start_date="2030-08-01",
            end_date="2030-08-01",
            total_capacity=8,
            available_capacity=6,
        )
        Booking.objects.create(
            customer=customer,
            listing=listing,
            availability=availability,
            participant_count=2,
            status=Booking.Status.PENDING,
            payment_status=Booking.PaymentStatus.PENDING,
            price_snapshot="125000.00",
            currency="TZS",
        )

        response = self.client.get(reverse("dashboard:overview"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["stats"], {
            "customers": 1,
            "organizations": 1,
            "pending_applications": 1,
            "verified_operators": 1,
            "published_listings": 1,
            "bookings": 1,
            "pending_bookings": 1,
            "accepted_bookings": 0,
            "completed_bookings": 0,
        })
        self.assertEqual(response.context["booking_statuses"], [{"status": "pending", "total": 1}])
        self.assertEqual(
            response.context["payment_statuses"],
            [{"payment_status": "pending", "total": 1}],
        )
        self.assertEqual(sum(item["value"] for item in response.context["booking_trend"]), 1)
        self.assertEqual(sum(item["value"] for item in response.context["customer_trend"]), 1)
        self.assertEqual(sum(item["value"] for item in response.context["operator_trend"]), 1)
