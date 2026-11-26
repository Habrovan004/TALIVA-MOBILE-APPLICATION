from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient

from accounts.models import RoleChangeAuditLog, UserProfile
from accounts.tokens import make_activation_token


class AccountEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_creates_inactive_customer_and_sends_activation_email(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "Customer@Example.com", "password": "Strong-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["code"], "activation_required")
        user = User.objects.get(email="customer@example.com")
        self.assertFalse(user.is_active)
        self.assertEqual(user.profile.role, UserProfile.Role.CUSTOMER)
        self.assertEqual(len(mail.outbox), 1)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            username="customer@example.com",
            email="customer@example.com",
            password="Strong-Taliva-123!",
        )

        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "Customer@example.com", "password": "Another-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_registration_returns_email_validation_details(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "not-an-email", "password": "Strong-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "validation_error")
        self.assertEqual(
            response.json()["message"],
            "The request contains invalid fields.",
        )
        self.assertIn("email", response.json()["fields"])
        self.assertIn("valid email", str(response.json()["fields"]["email"]))

    def test_registration_requires_email_and_password(self):
        response = self.client.post("/api/v1/auth/register/", {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"email", "password"})

    def test_registration_rejects_password_that_fails_django_validation(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "new-customer@example.com", "password": "password"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.json()["fields"])

    def test_registration_rejects_unexpected_fields(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "new-customer@example.com",
                "password": "Strong-Taliva-123!",
                "phone": "+255712345678",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Unexpected fields", str(response.json()["fields"]))
        self.assertFalse(User.objects.filter(email="new-customer@example.com").exists())

    def test_registration_cannot_assign_privileged_role(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "role-attempt@example.com",
                "password": "Strong-Taliva-123!",
                "role": "admin",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(email="role-attempt@example.com").exists())

    def test_duplicate_email_error_identifies_the_email_field(self):
        User.objects.create_user(
            username="existing@example.com",
            email="existing@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )

        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "existing@example.com", "password": "Another-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["fields"])
        self.assertIn("already exists", str(response.json()["fields"]["email"]))

    def test_login_and_current_user(self):
        user = User.objects.create_user(
            username="login@example.com",
            email="login@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)

        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "login@example.com", "password": "Strong-Taliva-123!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

        me = self.client.get("/api/v1/auth/me/", format="json")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["email"], "login@example.com")

    def test_invalid_login_returns_generic_error(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": "missing@example.com", "password": "Wrong-Password-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["code"], "invalid_credentials")

    def test_current_user_requires_authentication(self):
        response = self.client.get("/api/v1/auth/me/", format="json")

        self.assertEqual(response.status_code, 403)

    def test_logout_invalidates_authenticated_session(self):
        user = User.objects.create_user(
            username="logout@example.com",
            email="logout@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)
        self.client.force_login(user)

        logout = self.client.post("/api/v1/auth/logout/", {}, format="json")
        self.assertEqual(logout.status_code, 200)

        me = self.client.get("/api/v1/auth/me/", format="json")
        self.assertIn(me.status_code, (401, 403))


class PasswordResetEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_reset_request_uses_generic_response_and_sends_email(self):
        user = User.objects.create_user(
            username="reset@example.com",
            email="reset@example.com",
            password="Old-Taliva-123!",
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)

        response = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": "reset@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], "password_reset_requested")
        self.assertEqual(len(mail.outbox), 1)

    def test_unknown_email_receives_generic_response_without_email(self):
        response = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], "password_reset_requested")
        self.assertEqual(len(mail.outbox), 0)

    def test_valid_reset_changes_password(self):
        user = User.objects.create_user(
            username="confirm@example.com",
            email="confirm@example.com",
            password="Old-Taliva-123!",
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)

        response = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            {
                "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": default_token_generator.make_token(user),
                "new_password": "New-Taliva-456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("New-Taliva-456!"))

    def test_invalid_reset_token_is_rejected(self):
        user = User.objects.create_user(
            username="invalid@example.com",
            email="invalid@example.com",
            password="Old-Taliva-123!",
        )

        response = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            {
                "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": "invalid-token",
                "new_password": "New-Taliva-456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_or_expired_reset")


class AccountActivationEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_valid_activation_activates_account(self):
        user = User.objects.create_user(
            username="activate@example.com",
            email="activate@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        profile = UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)
        token = make_activation_token(user)

        response = self.client.post(
            "/api/v1/auth/activate/",
            {"token": token},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], "account_activated")
        user.refresh_from_db()
        profile.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(profile.email_verified)

    def test_invalid_activation_token_is_rejected(self):
        response = self.client.post(
            "/api/v1/auth/activate/",
            {"token": "invalid-token"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_or_expired_activation")

    def test_inactive_account_cannot_login(self):
        user = User.objects.create_user(
            username="inactive@example.com",
            email="inactive@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)

        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": "inactive@example.com", "password": "Strong-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "account_inactive")


class AccountLifecycleEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_user_can_deactivate_own_account_and_session(self):
        user = User.objects.create_user(
            username="deactivate@example.com",
            email="deactivate@example.com",
            password="Strong-Taliva-123!",
            is_active=True,
        )
        UserProfile.objects.create(
            user=user,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )
        self.client.force_login(user)

        response = self.client.post("/api/v1/auth/deactivate/", {}, format="json")

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_only_admin_role_can_reactivate_account(self):
        target = User.objects.create_user(
            username="target@example.com",
            email="target@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        UserProfile.objects.create(
            user=target,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )

        customer = User.objects.create_user(
            username="customer-admin-test@example.com",
            email="customer-admin-test@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=customer, role=UserProfile.Role.CUSTOMER)
        self.client.force_login(customer)

        response = self.client.post(
            "/api/v1/auth/reactivate/",
            {"user_id": target.id},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_role_can_reactivate_verified_account(self):
        target = User.objects.create_user(
            username="target2@example.com",
            email="target2@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        UserProfile.objects.create(
            user=target,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )

        admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN)
        self.client.force_login(admin)

        response = self.client.post(
            "/api/v1/auth/reactivate/",
            {"user_id": target.id},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        target.refresh_from_db()
        self.assertTrue(target.is_active)


class LoginAttemptThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_login_attempts_are_throttled_after_limit(self):
        statuses = []
        for _ in range(6):
            response = self.client.post(
                "/api/v1/auth/login/",
                {"email": "unknown@example.com", "password": "Wrong-Password-123!"},
                format="json",
            )
            statuses.append(response.status_code)

        self.assertIn(401, statuses)
        self.assertEqual(statuses[-1], 429)


class RoleChangeAuditTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_customer_cannot_change_own_role(self):
        user = User.objects.create_user(
            username="role-customer@example.com",
            email="role-customer@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(
            user=user,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )
        self.client.force_login(user)

        response = self.client.post(
            "/api/v1/auth/roles/change/",
            {"user_id": user.id, "new_role": "admin", "reason": "Self elevation attempt."},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_change_role_and_creates_audit_record(self):
        admin = User.objects.create_user(
            username="role-admin@example.com",
            email="role-admin@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(
            user=admin,
            role=UserProfile.Role.ADMIN,
            email_verified=True,
        )

        target = User.objects.create_user(
            username="role-target@example.com",
            email="role-target@example.com",
            password="Strong-Taliva-123!",
            is_active=True,
        )
        UserProfile.objects.create(
            user=target,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )

        self.client.force_login(admin)
        response = self.client.post(
            "/api/v1/auth/roles/change/",
            {"user_id": target.id, "new_role": "staff", "reason": "Approved staff appointment."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        target.refresh_from_db()
        target.profile.refresh_from_db()
        self.assertEqual(target.profile.role, UserProfile.Role.STAFF)
        self.assertTrue(target.is_staff)

        audit = RoleChangeAuditLog.objects.get(user=target)
        self.assertEqual(audit.previous_role, UserProfile.Role.CUSTOMER)
        self.assertEqual(audit.new_role, UserProfile.Role.STAFF)
        self.assertEqual(audit.changed_by, admin)

    def test_operator_role_requires_application_workflow(self):
        admin = User.objects.create_user(
            username="role-admin2@example.com",
            email="role-admin2@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(
            user=admin,
            role=UserProfile.Role.ADMIN,
            email_verified=True,
        )

        target = User.objects.create_user(
            username="role-target2@example.com",
            email="role-target2@example.com",
            password="Strong-Taliva-123!",
        )
        UserProfile.objects.create(
            user=target,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )

        self.client.force_login(admin)
        response = self.client.post(
            "/api/v1/auth/roles/change/",
            {
                "user_id": target.id,
                "new_role": "operator",
                "reason": "Operator application decision.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "operator_application_required")


class MobileJwtEndpointTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_mobile_login_returns_access_and_refresh_tokens(self):
        user = User.objects.create_user(
            username="mobile@example.com",
            email="mobile@example.com",
            password="Strong-Taliva-123!",
            is_active=True,
        )
        UserProfile.objects.create(
            user=user,
            role=UserProfile.Role.CUSTOMER,
            email_verified=True,
        )

        response = self.client.post(
            "/api/v1/auth/mobile/token/",
            {"email": "mobile@example.com", "password": "Strong-Taliva-123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())
        self.assertIn("refresh", response.json())

    def test_mobile_login_rejects_inactive_account(self):
        user = User.objects.create_user(
            username="mobile-inactive@example.com",
            email="mobile-inactive@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)

        response = self.client.post(
            "/api/v1/auth/mobile/token/",
            {"email": "mobile-inactive@example.com", "password": "Strong-Taliva-123!"},
            format="json",
        )

        self.assertIn(response.status_code, (400, 403))
