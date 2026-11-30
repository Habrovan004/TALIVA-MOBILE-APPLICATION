import re
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import AccountStatusAuditLog, RoleChangeAuditLog, UserProfile
from dashboard.models import DashboardAuditLog, UserDeletionAuditLog
from operators.models import (
    OperatorApplication,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    TALIVA_PUBLIC_BASE_URL="https://taliva.example.test",
    PASSWORD_RESET_BASE_URL="https://taliva.example.test/reset-password",
)
class DashboardUserManagementTests(TestCase):
    password = "Strong-Taliva-123!"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="user-management-admin@example.test",
            email="user-management-admin@example.test",
            password=self.password,
        )
        UserProfile.objects.create(user=self.admin, role=UserProfile.Role.ADMIN)
        self.client.force_login(self.admin)

    def create_user(self, email, role=UserProfile.Role.CUSTOMER, *, active=True, verified=True):
        user = User.objects.create_user(
            username=email,
            email=email,
            password=self.password,
            is_active=active,
        )
        UserProfile.objects.create(
            user=user,
            role=role,
            email_verified=verified,
        )
        return user

    def test_customer_and_staff_accounts_are_created_without_passwords(self):
        for role, email in (
            (UserProfile.Role.CUSTOMER, "created-customer@example.test"),
            (UserProfile.Role.STAFF, "created-staff@example.test"),
        ):
            with self.subTest(role=role):
                response = self.client.post(
                    reverse("dashboard:user-create"),
                    {
                        "email": email,
                        "first_name": "Neema",
                        "last_name": "Safari",
                        "role": role,
                        "reason": "Administrator requested a new account.",
                    },
                )
                user = User.objects.get(email=email)
                self.assertRedirects(response, reverse("dashboard:user-detail", args=[user.pk]))
                self.assertFalse(user.is_active)
                self.assertFalse(user.has_usable_password())
                self.assertEqual(user.profile.role, role)
                self.assertEqual(user.is_staff, role == UserProfile.Role.STAFF)
                self.assertTrue(
                    DashboardAuditLog.objects.filter(
                        target_type="user", target_id=str(user.pk), action="user_created"
                    ).exists()
                )
        self.assertEqual(len(__import__("django.core.mail").core.mail.outbox), 2)

    def test_operator_user_creates_pending_application_without_operator_access(self):
        response = self.client.post(
            reverse("dashboard:user-create"),
            {
                "email": "applicant@example.test",
                "first_name": "Amani",
                "last_name": "Moshi",
                "role": UserProfile.Role.OPERATOR,
                "reason": "Create an operator applicant account.",
                "legal_name": "Moshi Trails Limited",
                "trading_name": "Moshi Trails",
                "organization_email": "office@moshitrails.example.test",
                "phone": "+255700000077",
                "region": "Kilimanjaro",
                "address": "Moshi, Tanzania",
            },
        )
        user = User.objects.get(email="applicant@example.test")
        application = OperatorApplication.objects.get(applicant=user)
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[user.pk]))
        self.assertEqual(user.profile.role, UserProfile.Role.CUSTOMER)
        self.assertEqual(application.status, OperatorApplication.Status.PENDING)
        self.assertEqual(application.organization.status, OperatorOrganization.Status.PENDING)
        self.assertEqual(
            application.organization.verification.status,
            OperatorVerification.Status.PENDING,
        )
        self.assertFalse(OperatorMembership.objects.filter(user=user).exists())

    def test_creation_rejects_duplicate_email_and_admin_role(self):
        existing = self.create_user("already-used@example.test")
        response = self.client.post(
            reverse("dashboard:user-create"),
            {
                "email": existing.email,
                "role": UserProfile.Role.CUSTOMER,
                "reason": "Duplicate account test reason.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email already exists.")

        response = self.client.post(
            reverse("dashboard:user-create"),
            {
                "email": "attempt-admin@example.test",
                "role": UserProfile.Role.ADMIN,
                "reason": "Attempt to assign administrator.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="attempt-admin@example.test").exists())

    def test_operator_application_requires_organization_fields(self):
        response = self.client.post(
            reverse("dashboard:user-create"),
            {
                "email": "incomplete-operator@example.test",
                "role": UserProfile.Role.OPERATOR,
                "reason": "Missing organization data.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="incomplete-operator@example.test").exists())
        self.assertContains(response, "This field is required for an operator application.")

    def test_user_search_filter_and_detail_are_paginated_and_admin_protected(self):
        target = self.create_user("searched-user@example.test")
        response = self.client.get(reverse("dashboard:users"), {"q": "searched-user", "role": "customer"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["page_obj"].object_list), [target])
        self.assertEqual(
            self.client.get(reverse("dashboard:user-detail", args=[target.pk])).status_code,
            200,
        )

        self.client.logout()
        self.assertEqual(self.client.get(reverse("dashboard:users")).status_code, 302)
        for role in (
            UserProfile.Role.CUSTOMER,
            UserProfile.Role.OPERATOR,
            UserProfile.Role.STAFF,
        ):
            with self.subTest(role=role):
                user = self.create_user(f"unauthorized-{role}@example.test", role)
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse("dashboard:users")).status_code, 403)
                self.assertEqual(self.client.get(reverse("dashboard:user-create")).status_code, 403)

    def test_user_list_paginates_and_filters_account_status(self):
        for index in range(26):
            self.create_user(f"listed-{index}@example.test")
        inactive = self.create_user("listed-inactive@example.test", active=False, verified=False)
        response = self.client.get(reverse("dashboard:users"), {"role": "customer"})
        self.assertEqual(response.context["page_obj"].paginator.count, 27)
        self.assertEqual(len(response.context["page_obj"]), 25)
        self.assertTrue(response.context["page_obj"].has_next())
        second_page = self.client.get(reverse("dashboard:users"), {"role": "customer", "page": 2})
        self.assertEqual(len(second_page.context["page_obj"]), 2)
        inactive_page = self.client.get(
            reverse("dashboard:users"), {"role": "customer", "status": "inactive"}
        )
        self.assertEqual(list(inactive_page.context["page_obj"].object_list), [inactive])

    def test_profile_edit_ignores_privilege_fields_and_reverifies_email_change(self):
        target = self.create_user("before@example.test", active=True, verified=True)
        old_version = target.profile.session_version
        response = self.client.post(
            reverse("dashboard:user-edit", args=[target.pk]),
            {
                "email": "after@example.test",
                "first_name": "Updated",
                "last_name": "Name",
                "reason": "Corrected account contact details.",
                "role": UserProfile.Role.ADMIN,
                "is_active": "true",
                "is_staff": "true",
                "is_superuser": "true",
            },
        )
        target.refresh_from_db()
        target.profile.refresh_from_db()
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        self.assertEqual(target.profile.role, UserProfile.Role.CUSTOMER)
        self.assertFalse(target.is_staff)
        self.assertFalse(target.is_superuser)
        self.assertFalse(target.is_active)
        self.assertFalse(target.profile.email_verified)
        self.assertEqual(target.username, target.email)
        self.assertEqual(target.profile.session_version, old_version + 1)
        self.assertTrue(AccountStatusAuditLog.objects.filter(user=target, new_active=False).exists())
        self.assertTrue(
            DashboardAuditLog.objects.filter(
                target_id=str(target.pk), action="user_profile_updated"
            ).exists()
        )
        self.assertTrue(
            DashboardAuditLog.objects.filter(
                target_id=str(target.pk), action="user_email_verification_attempted"
            ).exists()
        )

    def test_profile_editor_rejects_other_users_email_duplicates(self):
        target = self.create_user("edit-target@example.test")
        other = self.create_user("edit-other@example.test")
        response = self.client.post(
            reverse("dashboard:user-edit", args=[target.pk]),
            {
                "email": other.email,
                "first_name": "Duplicate",
                "last_name": "Email",
                "reason": "Attempt duplicate email update.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email already exists.")
        target.refresh_from_db()
        self.assertEqual(target.email, "edit-target@example.test")

    def test_account_deactivation_and_reactivation_are_audited(self):
        target = self.create_user("status-change@example.test")
        for active in ("false", "true"):
            response = self.client.post(
                reverse("dashboard:user-status", args=[target.pk]),
                {"active": active, "reason": "Reviewed account status request."},
            )
            self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        target.refresh_from_db()
        self.assertTrue(target.is_active)
        self.assertEqual(AccountStatusAuditLog.objects.filter(user=target).count(), 2)
        self.assertEqual(
            DashboardAuditLog.objects.filter(target_id=str(target.pk), action__startswith="user_account_").count(),
            2,
        )

    def test_status_actions_protect_self_and_admin_accounts(self):
        self_response = self.client.post(
            reverse("dashboard:user-status", args=[self.admin.pk]),
            {"active": "false", "reason": "Do not disable administrator."},
        )
        self.assertEqual(self_response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

        superuser = User.objects.create_superuser(
            username="protected-root@example.test",
            email="protected-root@example.test",
            password=self.password,
        )
        response = self.client.post(
            reverse("dashboard:user-status", args=[superuser.pk]),
            {"active": "false", "reason": "Attempt to disable superuser."},
        )
        self.assertEqual(response.status_code, 302)
        superuser.refresh_from_db()
        self.assertTrue(superuser.is_active)
        self.assertEqual(
            self.client.get(reverse("dashboard:user-detail", args=[superuser.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("dashboard:user-edit", args=[superuser.pk])).status_code,
            403,
        )

    def test_user_status_actions_keep_csrf_protection(self):
        target = self.create_user("csrf-managed@example.test")
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        response = csrf_client.post(
            reverse("dashboard:user-status", args=[target.pk]),
            {"active": "false", "reason": "CSRF protection test reason."},
        )
        self.assertEqual(response.status_code, 403)
        target.refresh_from_db()
        self.assertTrue(target.is_active)

    def test_password_reset_uses_existing_email_workflow_and_audits_without_token_leak(self):
        target = self.create_user("reset-target@example.test")
        response = self.client.post(
            reverse("dashboard:user-password-reset", args=[target.pk]),
            {"reason": "User requested a password reset link."},
        )
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        from django.core.mail import outbox

        self.assertEqual(len(outbox), 1)
        reset_match = re.search(r"reset-password/([^/]+)/([^/]+)/", outbox[0].body)
        self.assertIsNotNone(reset_match)
        self.assertNotIn(reset_match.group(2), response["Location"])
        api = APIClient()
        completion = api.post(
            "/api/v1/auth/password-reset/confirm/",
            {
                "uid": reset_match.group(1),
                "token": reset_match.group(2),
                "new_password": "A-New-Strong-TALIVA-Password-2026!",
            },
            format="json",
        )
        self.assertEqual(completion.status_code, 200)
        target.refresh_from_db()
        self.assertTrue(target.check_password("A-New-Strong-TALIVA-Password-2026!"))
        event = DashboardAuditLog.objects.get(
            target_id=str(target.pk), action="user_password_reset_initiated"
        )
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.details["email_sent"], True)
        self.assertNotIn("token", str(event.details).lower())

    def test_password_reset_is_not_sent_for_inactive_account(self):
        target = self.create_user("inactive-reset@example.test", active=False)
        response = self.client.post(
            reverse("dashboard:user-password-reset", args=[target.pk]),
            {"reason": "Request reset for inactive account."},
        )
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        from django.core.mail import outbox

        self.assertEqual(outbox, [])
        self.assertTrue(
            DashboardAuditLog.objects.filter(
                target_id=str(target.pk),
                action="user_password_reset_initiated",
                details__email_sent=False,
            ).exists()
        )

    def test_activation_invitation_can_be_resent_for_pending_accounts(self):
        target = self.create_user("pending-invite@example.test", active=False, verified=False)
        response = self.client.post(
            reverse("dashboard:user-activation-resend", args=[target.pk]),
            {"reason": "User did not receive the invitation."},
        )
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        from django.core.mail import outbox

        self.assertEqual(len(outbox), 1)
        self.assertTrue(
            DashboardAuditLog.objects.filter(
                target_id=str(target.pk),
                action="user_activation_email_attempted",
                details__email_sent=True,
            ).exists()
        )

    def test_permanent_deletion_retains_independent_immutable_audit(self):
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        from rest_framework_simplejwt.tokens import RefreshToken

        target = self.create_user("retained-user@example.test")
        target_id = target.pk
        refresh_value = str(RefreshToken.for_user(target))
        self.assertTrue(OutstandingToken.objects.filter(user=target).exists())
        from django.contrib.sessions.backends.db import SessionStore

        session = SessionStore()
        session["_auth_user_id"] = str(target.pk)
        session["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
        session.save()
        response = self.client.post(
            reverse("dashboard:user-delete", args=[target_id]),
            {"reason": "Duplicate test account; deletion approved.", "confirmed": "on"},
        )
        self.assertRedirects(response, reverse("dashboard:users"))
        self.assertFalse(User.objects.filter(pk=target_id).exists())
        self.assertFalse(OutstandingToken.objects.filter(user_id=target_id).exists())
        self.assertFalse(Session.objects.filter(session_key=session.session_key).exists())
        audit = UserDeletionAuditLog.objects.get(deleted_user_id=target_id)
        self.assertEqual(audit.deleted_email, "retained-user@example.test")
        self.assertEqual(audit.deleted_role, UserProfile.Role.CUSTOMER)
        self.assertEqual(audit.actor, self.admin)
        self.assertEqual(audit.actor_email, self.admin.email)
        self.assertEqual(audit.reason, "Duplicate test account; deletion approved.")
        self.assertContains(self.client.get(reverse("dashboard:audit-logs")), "User permanently deleted")
        filtered_audit = self.client.get(
            reverse("dashboard:audit-logs"),
            {"source": "user_deletion", "q": "retained-user@example.test"},
        )
        self.assertEqual(filtered_audit.context["page_obj"].paginator.count, 1)
        refresh_response = APIClient().post(
            "/api/v1/auth/mobile/token/refresh/", {"refresh": refresh_value}, format="json"
        )
        self.assertEqual(refresh_response.status_code, 401)
        with self.assertRaises(RuntimeError):
            audit.save()
        with self.assertRaises(RuntimeError):
            audit.delete()
        with self.assertRaises(RuntimeError):
            UserDeletionAuditLog.objects.filter(pk=audit.pk).update(reason="changed")
        with self.assertRaises(RuntimeError):
            UserDeletionAuditLog.objects.filter(pk=audit.pk).delete()

    def test_deletion_is_blocked_by_booking_payment_status(self):
        from datetime import date
        from decimal import Decimal

        from bookings.models import Booking
        from marketplace.models import Listing, ListingAvailability, ListingCategory

        target = self.create_user("booking-retained@example.test")
        org = OperatorOrganization.objects.create(
            legal_name="History Tours Ltd", trading_name="History Tours",
            email="history-operator@example.test", phone="+255700000078",
            region="Arusha", address="Arusha",
        )
        category = ListingCategory.objects.create(name="Safari", slug="safari")
        listing = Listing.objects.create(
            organization=org, category=category, title="Safari", description="Tour",
            price=Decimal("100"), duration_hours=4, capacity=4,
        )
        availability = ListingAvailability.objects.create(
            listing=listing, start_date=date(2030, 1, 1), end_date=date(2030, 1, 1),
            total_capacity=4, available_capacity=3,
        )
        booking = Booking.objects.create(
            customer=target, listing=listing, availability=availability,
            participant_count=1, status=Booking.Status.COMPLETED,
            payment_status=Booking.PaymentStatus.PAID, price_snapshot=Decimal("100"),
        )
        response = self.client.post(
            reverse("dashboard:user-delete", args=[target.pk]),
            {"reason": "Attempt deletion with retained booking.", "confirmed": "on"},
        )
        self.assertRedirects(response, reverse("dashboard:user-detail", args=[target.pk]))
        self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.assertTrue(Booking.objects.filter(pk=booking.pk).exists())
        self.assertFalse(UserDeletionAuditLog.objects.exists())
        detail = self.client.get(reverse("dashboard:user-detail", args=[target.pk]))
        self.assertContains(detail, "booking or payment history")
        self.assertContains(detail, "deactivate this user")

    def test_deletion_is_blocked_by_membership_and_account_audit_history(self):
        target = self.create_user("operator-member@example.test")
        organization = OperatorOrganization.objects.create(
            legal_name="Member Tours Ltd", trading_name="Member Tours",
            email="member-operator@example.test", phone="+255700000079",
            region="Arusha", address="Arusha",
        )
        OperatorMembership.objects.create(
            user=target, organization=organization, role=OperatorMembership.Role.OWNER
        )
        for _ in range(2):
            response = self.client.post(
                reverse("dashboard:user-delete", args=[target.pk]),
                {"reason": "Attempt delete with retained records.", "confirmed": "on"},
            )
            self.assertEqual(response.status_code, 302)
            self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.assertFalse(UserDeletionAuditLog.objects.exists())
        self.assertTrue(OperatorMembership.objects.filter(user=target).exists())

        other = self.create_user("audit-retained@example.test")
        AccountStatusAuditLog.objects.create(
            user=other, changed_by=self.admin, previous_active=True,
            new_active=False, reason="Retained account history.",
        )
        self.client.post(
            reverse("dashboard:user-delete", args=[other.pk]),
            {"reason": "Attempt delete with retained records.", "confirmed": "on"},
        )
        self.assertTrue(User.objects.filter(pk=other.pk).exists())
        self.assertTrue(AccountStatusAuditLog.objects.filter(user=other).exists())

    def test_operator_application_history_blocks_deletion(self):
        target = self.create_user("applicant-retained@example.test")
        organization = OperatorOrganization.objects.create(
            legal_name="Applicant Tours Ltd", trading_name="Applicant Tours",
            email="applicant-org@example.test", phone="+255700000080",
            region="Arusha", address="Arusha",
        )
        application = OperatorApplication.objects.create(
            applicant=target, organization=organization,
            status=OperatorApplication.Status.REJECTED,
            reviewed_by=self.admin,
        )
        response = self.client.post(
            reverse("dashboard:user-delete", args=[target.pk]),
            {"reason": "Attempt deletion after operator review.", "confirmed": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.assertTrue(OperatorApplication.objects.filter(pk=application.pk).exists())
        self.assertFalse(UserDeletionAuditLog.objects.exists())

    def test_delete_requires_post_confirmation_reason_and_admin_authorization(self):
        target = self.create_user("delete-protected@example.test")
        delete_url = reverse("dashboard:user-delete", args=[target.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 405)
        self.client.post(delete_url, {"reason": "Long enough deletion reason."})
        self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.client.post(delete_url, {"confirmed": "on"})
        self.assertTrue(User.objects.filter(pk=target.pk).exists())
        self.assertEqual(self.client.post(reverse("dashboard:user-delete", args=[999999])).status_code, 404)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        self.assertEqual(
            csrf_client.post(
                delete_url,
                {"reason": "Deletion requires a valid CSRF token.", "confirmed": "on"},
            ).status_code,
            403,
        )
        self.assertTrue(User.objects.filter(pk=target.pk).exists())

        self.client.logout()
        self.assertEqual(self.client.post(delete_url).status_code, 302)
        customer = self.create_user("ordinary-delete@example.test")
        self.client.force_login(customer)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.assertTrue(User.objects.filter(pk=target.pk).exists())

    def test_self_admin_and_superuser_deletion_are_blocked(self):
        self.assertEqual(
            self.client.get(reverse("dashboard:user-detail", args=[self.admin.pk])).status_code,
            200,
        )
        self_response = self.client.post(
            reverse("dashboard:user-delete", args=[self.admin.pk]),
            {"reason": "Attempt to delete own account.", "confirmed": "on"},
        )
        self.assertEqual(self_response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        root = User.objects.create_superuser(
            username="deletion-root@example.test", email="deletion-root@example.test", password=self.password
        )
        response = self.client.post(
            reverse("dashboard:user-delete", args=[root.pk]),
            {"reason": "Attempt to delete protected root.", "confirmed": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=root.pk).exists())


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ConcurrentUserDeletionTests(TransactionTestCase):
    reset_sequences = True

    def test_concurrent_deletion_requests_only_create_one_audit(self):
        from django.db import connection

        if connection.vendor != "postgresql":
            self.skipTest("Row-lock concurrency behavior requires PostgreSQL.")
        from dashboard.services_users import permanently_delete_dashboard_user

        actor = User.objects.create_user(
            username="concurrent-admin@example.test",
            email="concurrent-admin@example.test",
            password="pw",
        )
        UserProfile.objects.create(user=actor, role=UserProfile.Role.ADMIN)
        target = User.objects.create_user(
            username="concurrent-target@example.test",
            email="concurrent-target@example.test",
            password="pw",
        )
        UserProfile.objects.create(user=target, role=UserProfile.Role.CUSTOMER)
        target_id, actor_id = target.pk, actor.pk
        barrier = Barrier(2)

        def delete_target():
            close_old_connections()
            barrier.wait(timeout=10)
            try:
                from django.contrib.auth.models import User as ThreadUser

                permanently_delete_dashboard_user(
                    user_id=target_id,
                    actor=ThreadUser.objects.get(pk=actor_id),
                    reason="Concurrent duplicate deletion request.",
                )
                return "deleted"
            except ValidationError:
                return "already removed"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _index: delete_target(), range(2)))

        self.assertCountEqual(outcomes, ["deleted", "already removed"])
        self.assertFalse(User.objects.filter(pk=target_id).exists())
        self.assertEqual(UserDeletionAuditLog.objects.filter(deleted_user_id=target_id).count(), 1)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AdminRoleEscalationTests(TestCase):
    def test_dashboard_admin_cannot_promote_user_to_admin_through_role_api(self):
        admin = User.objects.create_user(
            username="ordinary-admin@example.test", email="ordinary-admin@example.test", password="pw"
        )
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN)
        target = User.objects.create_user(
            username="ordinary-target@example.test",
            email="ordinary-target@example.test",
            password="pw",
        )
        UserProfile.objects.create(
            user=target, role=UserProfile.Role.CUSTOMER, email_verified=True
        )
        client = APIClient()
        client.force_login(admin)

        response = client.post(
            "/api/v1/auth/roles/change/",
            {"user_id": target.pk, "new_role": "admin", "reason": "Promotion request."},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        target.refresh_from_db()
        self.assertEqual(target.profile.role, UserProfile.Role.CUSTOMER)
        self.assertFalse(RoleChangeAuditLog.objects.filter(user=target).exists())
        privileged_response = client.post(
            "/api/v1/auth/admin-roles/promote/",
            {"user_id": target.pk, "reason": "Unauthorized admin promotion."},
            format="json",
        )
        self.assertEqual(privileged_response.status_code, 403)

    def test_superuser_can_promote_verified_account_and_role_change_is_audited(self):
        superuser = User.objects.create_superuser(
            username="role-root@example.test", email="role-root@example.test", password="pw"
        )
        target = User.objects.create_user(
            username="promoted-admin@example.test",
            email="promoted-admin@example.test",
            password="pw",
        )
        UserProfile.objects.create(
            user=target, role=UserProfile.Role.CUSTOMER, email_verified=True
        )
        client = APIClient()
        client.force_login(superuser)

        generic_response = client.post(
            "/api/v1/auth/roles/change/",
            {"user_id": target.pk, "new_role": "admin", "reason": "Approved privileged appointment."},
            format="json",
        )
        self.assertEqual(generic_response.status_code, 403)
        response = client.post(
            "/api/v1/auth/admin-roles/promote/",
            {"user_id": target.pk, "reason": "Approved privileged appointment."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        target.refresh_from_db()
        self.assertEqual(target.profile.role, UserProfile.Role.ADMIN)
        self.assertTrue(
            RoleChangeAuditLog.objects.filter(
                user=target, changed_by=superuser, new_role=UserProfile.Role.ADMIN
            ).exists()
        )
