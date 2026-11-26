from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import UserProfile
from operators.models import (
    OperatorApplication,
    OperatorMembership,
    OperatorOrganization,
)


class OperatorApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def create_user(self, email, role=UserProfile.Role.CUSTOMER, active=True):
        user = User.objects.create_user(
            username=email,
            email=email,
            password="Strong-Taliva-123!",
            is_active=active,
        )
        UserProfile.objects.create(
            user=user,
            role=role,
            email_verified=True,
        )
        return user

    def test_authenticated_customer_can_submit_application(self):
        user = self.create_user("applicant@example.com")
        self.client.force_login(user)

        response = self.client.post(
            "/api/v1/operators/applications/",
            {
                "organization": {
                    "legal_name": "Test Tours Limited",
                    "trading_name": "Test Tours",
                    "email": "tour@example.com",
                    "phone": "+255700000001",
                    "country": "Tanzania",
                    "region": "Arusha",
                    "address": "Arusha",
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], OperatorApplication.Status.PENDING)

    def test_unauthenticated_application_is_rejected(self):
        response = self.client.post("/api/v1/operators/applications/", {}, format="json")

        self.assertIn(response.status_code, (401, 403))

    def test_customer_cannot_review_application(self):
        applicant = self.create_user("review-applicant@example.com")
        customer = self.create_user("reviewer-customer@example.com")

        organization = OperatorOrganization.objects.create(
            legal_name="Review Tours Limited",
            trading_name="Review Tours",
            email="review-tour@example.com",
            phone="+255700000002",
            country="Tanzania",
            region="Kilimanjaro",
            address="Moshi",
        )
        application = OperatorApplication.objects.create(
            applicant=applicant,
            organization=organization,
        )

        self.client.force_login(customer)
        response = self.client.post(
            f"/api/v1/operators/applications/{application.id}/review/",
            {"decision": "approved", "review_notes": "Approved for test."},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_non_member_cannot_view_organization(self):
        owner = self.create_user("owner@example.com")
        outsider = self.create_user("outsider@example.com")

        organization = OperatorOrganization.objects.create(
            legal_name="Private Tours Limited",
            trading_name="Private Tours",
            email="private@example.com",
            phone="+255700000003",
            country="Tanzania",
            region="Arusha",
            address="Arusha",
        )
        OperatorMembership.objects.create(
            organization=organization,
            user=owner,
            role=OperatorMembership.Role.OWNER,
        )

        self.client.force_login(outsider)
        response = self.client.get(
            f"/api/v1/operators/organizations/{organization.id}/",
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_approval_creates_owner_membership(self):
        applicant = self.create_user("approved-applicant@example.com")
        admin = self.create_user("operator-admin@example.com", UserProfile.Role.ADMIN)

        organization = OperatorOrganization.objects.create(
            legal_name="Approved Tours Limited",
            trading_name="Approved Tours",
            email="approved-tour@example.com",
            phone="+255700000004",
            country="Tanzania",
            region="Arusha",
            address="Arusha",
        )
        application = OperatorApplication.objects.create(
            applicant=applicant,
            organization=organization,
        )

        self.client.force_login(admin)
        response = self.client.post(
            f"/api/v1/operators/applications/{application.id}/review/",
            {"decision": "approved", "review_notes": "Approved after review."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        applicant.profile.refresh_from_db()
        self.assertEqual(applicant.profile.role, UserProfile.Role.OPERATOR)
        self.assertTrue(
            OperatorMembership.objects.filter(
                organization=organization,
                user=applicant,
                role=OperatorMembership.Role.OWNER,
                is_active=True,
            ).exists()
        )
