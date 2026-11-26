from django.contrib.auth.models import User
from django.test import TestCase

from operators.models import (
    OperatorApplication,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)


class OperatorOrganizationModelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="Strong-Taliva-123!",
        )
        self.organization = OperatorOrganization.objects.create(
            legal_name="Example Tours Limited",
            trading_name="Example Tours",
            email="operator@example.com",
            phone="+255700000000",
            country="Tanzania",
            region="Arusha",
            address="Arusha, Tanzania",
        )
        OperatorVerification.objects.create(organization=self.organization)

    def test_application_starts_pending(self):
        application = OperatorApplication.objects.create(
            applicant=self.owner,
            organization=self.organization,
        )

        self.assertEqual(application.status, OperatorApplication.Status.PENDING)

    def test_membership_roles_are_explicit(self):
        membership = OperatorMembership.objects.create(
            organization=self.organization,
            user=self.owner,
            role=OperatorMembership.Role.OWNER,
        )

        self.assertEqual(membership.role, OperatorMembership.Role.OWNER)

    def test_verification_starts_pending(self):
        self.assertEqual(
            self.organization.verification.status,
            OperatorVerification.Status.PENDING,
        )
