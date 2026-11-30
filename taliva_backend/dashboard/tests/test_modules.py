import tempfile
from datetime import date
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import AccountStatusAuditLog, RoleChangeAuditLog, UserProfile
from bookings.models import Booking, BookingStatusHistory
from dashboard.models import DashboardAuditLog
from marketplace.models import (
    Listing,
    ListingAvailability,
    ListingCategory,
    ListingDestination,
)
from operators.models import (
    OperatorApplication,
    OperatorAuditLog,
    OperatorDocument,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DashboardManagementTests(TestCase):
    password = "Strong-Taliva-123!"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="dashboard-admin@example.test",
            email="dashboard-admin@example.test",
            password=self.password,
            is_staff=True,
        )
        UserProfile.objects.create(
            user=self.admin,
            role=UserProfile.Role.ADMIN,
            email_verified=True,
        )
        self.client.force_login(self.admin)

    def make_customer(self, email="traveller@example.test", *, verified=True):
        customer = User.objects.create_user(
            username=email,
            email=email,
            first_name="Asha",
            last_name="Moshi",
            password=self.password,
        )
        UserProfile.objects.create(
            user=customer,
            role=UserProfile.Role.CUSTOMER,
            email_verified=verified,
        )
        return customer

    def make_operator(self, *, status="active", verification="approved"):
        owner = self.make_customer("owner@example.test")
        organization = OperatorOrganization.objects.create(
            legal_name="Kilimanjaro Trails Ltd",
            trading_name="Kilimanjaro Trails",
            email="trails@example.test",
            phone="+255700000002",
            region="Kilimanjaro",
            address="Moshi, Tanzania",
            status=status,
        )
        OperatorApplication.objects.create(applicant=owner, organization=organization)
        OperatorMembership.objects.create(
            organization=organization,
            user=owner,
            role=OperatorMembership.Role.OWNER,
        )
        OperatorVerification.objects.create(organization=organization, status=verification)
        return owner, organization

    def make_listing(self, organization, *, status=Listing.Status.PUBLISHED):
        category = ListingCategory.objects.create(name="Walking tour", slug="walking-tour")
        listing = Listing.objects.create(
            organization=organization,
            category=category,
            title="Moshi coffee and culture walk",
            description="A local guided walk in Moshi.",
            price="80000.00",
            duration_hours=3,
            capacity=8,
            status=status,
        )
        return listing

    def make_booking(self, customer, listing, *, status=Booking.Status.PENDING, available=4):
        availability = ListingAvailability.objects.create(
            listing=listing,
            start_date=date(2030, 8, 1),
            end_date=date(2030, 8, 1),
            start_time="09:00",
            total_capacity=8,
            available_capacity=available,
        )
        return Booking.objects.create(
            customer=customer,
            listing=listing,
            availability=availability,
            participant_count=2,
            status=status,
            payment_status=Booking.PaymentStatus.PENDING,
            price_snapshot=listing.price,
            currency=listing.currency,
        )

    def test_customer_search_filter_detail_and_status_audit(self):
        customer = self.make_customer()
        other = self.make_customer("other@example.test")
        other.is_active = False
        other.save(update_fields=["is_active"])

        response = self.client.get(reverse("dashboard:customers"), {"q": "Asha", "status": "active"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["page_obj"].object_list), [customer])

        detail_url = reverse("dashboard:customer-detail", args=[customer.pk])
        response = self.client.post(
            reverse("dashboard:customer-status", args=[customer.pk]),
            {"active": "false", "reason": "Duplicate account review."},
        )
        self.assertRedirects(response, detail_url)
        customer.refresh_from_db()
        self.assertFalse(customer.is_active)
        audit = AccountStatusAuditLog.objects.get(user=customer)
        self.assertEqual(audit.changed_by, self.admin)
        with self.assertRaises(RuntimeError):
            AccountStatusAuditLog.objects.filter(pk=audit.pk).update(reason="tampered")
        with self.assertRaises(RuntimeError):
            AccountStatusAuditLog.objects.filter(pk=audit.pk).delete()

        self.assertEqual(self.client.get(detail_url).status_code, 200)

    def test_customer_cannot_be_reactivated_before_email_verification(self):
        customer = self.make_customer(verified=False)
        customer.is_active = False
        customer.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("dashboard:customer-status", args=[customer.pk]),
            {"active": "true", "reason": "Requested reactivation."},
        )

        customer.refresh_from_db()
        self.assertFalse(customer.is_active)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(AccountStatusAuditLog.objects.filter(user=customer).exists())

    def test_operator_application_review_and_rejection_reason(self):
        owner, organization = self.make_operator(status="pending", verification="pending")
        application = organization.application

        missing_reason = self.client.post(
            reverse("dashboard:application-review", args=[organization.pk]),
            {"decision": "rejected", "reason": ""},
        )
        self.assertRedirects(missing_reason, reverse("dashboard:operator-detail", args=[organization.pk]))
        application.refresh_from_db()
        self.assertEqual(application.status, OperatorApplication.Status.PENDING)

        approved = self.client.post(
            reverse("dashboard:application-review", args=[organization.pk]),
            {"decision": "approved", "reason": "Business documents reviewed."},
        )
        self.assertRedirects(approved, reverse("dashboard:operator-detail", args=[organization.pk]))
        application.refresh_from_db()
        organization.refresh_from_db()
        owner.profile.refresh_from_db()
        self.assertEqual(application.status, OperatorApplication.Status.APPROVED)
        self.assertEqual(organization.status, OperatorOrganization.Status.ACTIVE)
        self.assertEqual(owner.profile.role, UserProfile.Role.OPERATOR)
        self.assertTrue(
            OperatorAuditLog.objects.filter(
                organization=organization,
                action="operator_application_reviewed",
                actor=self.admin,
            ).exists()
        )

    def test_operator_verification_suspend_and_reactivation_are_audited(self):
        _owner, organization = self.make_operator()
        response = self.client.post(
            reverse("dashboard:organization-status", args=[organization.pk]),
            {"suspended": "true", "reason": "Safety review in progress."},
        )
        organization.refresh_from_db()
        verification = organization.verification
        verification.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(organization.status, OperatorOrganization.Status.SUSPENDED)
        self.assertEqual(verification.status, OperatorVerification.Status.SUSPENDED)

        response = self.client.post(
            reverse("dashboard:organization-status", args=[organization.pk]),
            {"suspended": "false", "reason": "Safety review cleared."},
        )
        organization.refresh_from_db()
        verification.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(organization.status, OperatorOrganization.Status.ACTIVE)
        self.assertEqual(verification.status, OperatorVerification.Status.APPROVED)
        self.assertEqual(
            OperatorAuditLog.objects.filter(
                organization=organization,
                action__in=["organization_suspended", "organization_reactivated"],
            ).count(),
            2,
        )

    def test_suspension_preserves_bookings_and_reserved_capacity(self):
        customer = self.make_customer("booker@example.test")
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization)
        booking = self.make_booking(customer, listing, available=4)
        before_capacity = booking.availability.available_capacity

        self.client.post(
            reverse("dashboard:organization-status", args=[organization.pk]),
            {"suspended": "true", "reason": "Compliance review."},
        )

        booking.refresh_from_db()
        booking.availability.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertEqual(booking.availability.available_capacity, before_capacity)

    def test_booking_filter_detail_transition_and_capacity_ledger(self):
        customer = self.make_customer()
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization)
        booking = self.make_booking(customer, listing, available=4)
        detail_url = reverse("dashboard:booking-detail", args=[booking.pk])

        listing_response = self.client.get(reverse("dashboard:bookings"), {"status": "pending", "payment": "pending"})
        self.assertEqual(listing_response.status_code, 200)
        self.assertEqual(list(listing_response.context["page_obj"].object_list), [booking])
        self.assertEqual(self.client.get(detail_url).status_code, 200)

        response = self.client.post(
            reverse("dashboard:booking-transition", args=[booking.pk]),
            {"status": "rejected", "reason": "Operator could not run this date."},
        )
        booking.refresh_from_db()
        booking.availability.refresh_from_db()
        self.assertRedirects(response, detail_url)
        self.assertEqual(booking.status, Booking.Status.REJECTED)
        self.assertEqual(booking.availability.available_capacity, 6)
        history = BookingStatusHistory.objects.filter(booking=booking).latest("created_at")
        self.assertEqual(history.actor, self.admin)
        with self.assertRaises(RuntimeError):
            BookingStatusHistory.objects.filter(pk=history.pk).delete()

    def test_marketplace_destination_category_and_listing_decisions(self):
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization, status=Listing.Status.DRAFT)

        destination_response = self.client.post(
            reverse("dashboard:destinations"),
            {"name": "Lake Manyara", "region": "Arusha", "country": "Tanzania"},
        )
        self.assertRedirects(destination_response, reverse("dashboard:destinations"))
        destination = ListingDestination.objects.get(name="Lake Manyara")
        self.assertEqual(self.client.get(reverse("dashboard:destination-edit", args=[destination.pk])).status_code, 200)

        category_response = self.client.post(
            reverse("dashboard:categories"),
            {"name": "Birding", "slug": "birding", "is_active": "on"},
        )
        self.assertRedirects(category_response, reverse("dashboard:categories"))
        category = ListingCategory.objects.get(slug="birding")
        self.assertEqual(self.client.get(reverse("dashboard:category-edit", args=[category.pk])).status_code, 200)

        response = self.client.post(
            reverse("dashboard:listing-decision", args=[listing.pk]),
            {"status": "published", "reason": "Content reviewed."},
        )
        listing.refresh_from_db()
        self.assertRedirects(response, reverse("dashboard:listing-detail", args=[listing.pk]))
        self.assertEqual(listing.status, Listing.Status.PUBLISHED)
        listing.destinations.add(destination)
        self.assertEqual(self.client.get(reverse("dashboard:listing-detail", args=[listing.pk])).status_code, 200)

        response = self.client.post(
            reverse("dashboard:listing-decision", args=[listing.pk]),
            {"status": "paused", "reason": "Seasonal pause."},
        )
        listing.refresh_from_db()
        self.assertEqual(listing.status, Listing.Status.PAUSED)
        self.assertTrue(
            OperatorAuditLog.objects.filter(
                organization=organization,
                action="listing_status_changed",
                actor=self.admin,
            ).exists()
        )

    def test_audit_system_and_notifications_pages_render(self):
        customer = self.make_customer()
        AccountStatusAuditLog.objects.create(
            user=customer,
            changed_by=self.admin,
            previous_active=True,
            new_active=False,
            reason="Test audit entry",
        )
        audit_response = self.client.get(reverse("dashboard:audit-logs"))
        self.assertEqual(audit_response.status_code, 200)
        self.assertEqual(audit_response.context["page_obj"].paginator.count, 1)
        self.assertContains(audit_response, 'data-theme="dark"')
        self.assertContains(audit_response, "data-theme-toggle")
        self.assertContains(audit_response, "localStorage.getItem")
        self.assertEqual(self.client.get(reverse("dashboard:system")).status_code, 200)
        _owner, organization = self.make_operator(status="pending", verification="pending")
        notifications_response = self.client.get(reverse("dashboard:notifications"))
        self.assertEqual(notifications_response.status_code, 200)
        self.assertEqual(notifications_response.context["event_page"].paginator.count, 2)
        self.assertContains(notifications_response, organization.trading_name)

    def test_audit_page_projects_each_source_with_actor_subject_and_detail(self):
        customer = self.make_customer()
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization)
        booking = self.make_booking(customer, listing)
        BookingStatusHistory.objects.create(
            booking=booking,
            previous_status="",
            new_status=Booking.Status.PENDING,
            actor=None,
            reason="Booking audit reason",
        )
        AccountStatusAuditLog.objects.create(
            user=customer,
            changed_by=self.admin,
            previous_active=False,
            new_active=True,
            reason="Account audit reason",
        )
        RoleChangeAuditLog.objects.create(
            user=customer,
            changed_by=self.admin,
            previous_role="customer",
            new_role="operator",
            reason="Role audit reason",
        )
        OperatorAuditLog.objects.create(
            organization=organization,
            actor=self.admin,
            action="operator_application_reviewed",
            details={"decision": "rejected", "review_notes": "Operator audit reason"},
        )
        DashboardAuditLog.objects.create(
            actor=self.admin,
            action="destination_created",
            target_type="destination",
            target_id="47",
            details={"name": "Dashboard audit reason"},
        )

        response = self.client.get(reverse("dashboard:audit-logs"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].paginator.count, 5)
        self.assertContains(response, "Account audit reason")
        self.assertContains(response, "Role audit reason")
        self.assertContains(response, "System")
        self.assertContains(response, "Operator audit reason")
        self.assertContains(response, "Dashboard audit reason")
        self.assertContains(response, "Booking audit reason")
        self.assertContains(response, customer.email)
        self.assertContains(response, organization.trading_name)
        self.assertContains(response, f"Booking #{booking.pk}")
        events = {event["record_source"]: event for event in response.context["page_obj"]}
        self.assertEqual(events["booking"]["display_actor"], "System")
        self.assertEqual(events["operator"]["display_actor"], self.admin.email)
        self.assertEqual(events["dashboard"]["display_type"], "Dashboard activity")
        self.assertEqual(events["operator"]["display_action"], "Operator application reviewed")

    def test_audit_search_includes_json_details_for_operator_and_dashboard_events(self):
        _owner, organization = self.make_operator()
        OperatorAuditLog.objects.create(
            organization=organization,
            actor=self.admin,
            action="operator_verification_reviewed",
            details={"notes": "Distinctive operator audit note"},
        )
        DashboardAuditLog.objects.create(
            actor=self.admin,
            action="destination_created",
            target_type="destination",
            target_id="91",
            details={"name": "Distinctive dashboard audit note"},
        )

        for query, expected in (
            ("Distinctive operator audit note", "operator"),
            ("Distinctive dashboard audit note", "dashboard"),
        ):
            with self.subTest(query=query):
                response = self.client.get(reverse("dashboard:audit-logs"), {"q": query})
                self.assertEqual(response.status_code, 200)
                events = list(response.context["page_obj"].object_list)
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["record_source"], expected)

    def test_audit_date_and_activity_filters_preserve_matching_event(self):
        customer = self.make_customer()
        AccountStatusAuditLog.objects.create(
            user=customer,
            changed_by=self.admin,
            previous_active=True,
            new_active=False,
            reason="Filter test reason",
        )
        response = self.client.get(
            reverse("dashboard:audit-logs"),
            {
                "source": "account",
                "activity": "deactivated",
                "from_date": date.today().isoformat(),
                "to_date": date.today().isoformat(),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        self.assertContains(response, "Filter test reason")

    def test_audit_pagination_is_stable_and_empty_state_is_shown(self):
        empty_response = self.client.get(reverse("dashboard:audit-logs"))
        self.assertEqual(empty_response.status_code, 200)
        self.assertContains(empty_response, "No audit records match")

        DashboardAuditLog.objects.bulk_create(
            [
                DashboardAuditLog(
                    actor=self.admin,
                    action="destination_created",
                    target_type="destination",
                    target_id=str(index),
                    details={"name": f"Destination {index}"},
                )
                for index in range(51)
            ]
        )
        first_page = self.client.get(reverse("dashboard:audit-logs"), {"source": "dashboard"})
        second_page = self.client.get(
            reverse("dashboard:audit-logs"), {"source": "dashboard", "page": 2}
        )
        self.assertEqual(first_page.context["page_obj"].paginator.count, 51)
        self.assertEqual(len(first_page.context["page_obj"]), 50)
        self.assertTrue(first_page.context["page_obj"].has_next())
        self.assertEqual(len(second_page.context["page_obj"]), 1)

    def test_audit_page_is_admin_only_and_dashboard_audit_is_immutable(self):
        audit = DashboardAuditLog.objects.create(
            actor=self.admin,
            action="destination_created",
            target_type="destination",
            target_id="12",
            details={"name": "Protected history"},
        )
        with self.assertRaises(RuntimeError):
            audit.save()
        with self.assertRaises(RuntimeError):
            audit.delete()
        with self.assertRaises(RuntimeError):
            DashboardAuditLog.objects.filter(pk=audit.pk).update(action="tampered")
        with self.assertRaises(RuntimeError):
            DashboardAuditLog.objects.filter(pk=audit.pk).delete()
        with self.assertRaises(RuntimeError):
            DashboardAuditLog.objects.bulk_update([audit], ["action"])

        self.client.logout()
        anonymous_response = self.client.get(reverse("dashboard:audit-logs"))
        self.assertEqual(anonymous_response.status_code, 302)

        customer = self.make_customer("audit-customer@example.test")
        self.client.force_login(customer)
        customer_response = self.client.get(reverse("dashboard:audit-logs"))
        self.assertEqual(customer_response.status_code, 403)

    def test_superuser_has_dashboard_access(self):
        superuser = User.objects.create_superuser(
            username="root@example.test",
            email="root@example.test",
            password=self.password,
        )
        self.client.force_login(superuser)
        self.assertEqual(self.client.get(reverse("dashboard:overview")).status_code, 200)

    def test_private_operator_documents_require_administrator_access(self):
        owner, organization = self.make_operator()
        document = OperatorDocument.objects.create(
            organization=organization,
            name="Business licence",
            file="operator_documents/private-licence.pdf",
            uploaded_by=owner,
        )
        self.client.logout()
        response = self.client.get(reverse("dashboard:operator-document", args=[document.pk]))
        self.assertRedirects(
            response,
            f"{reverse('dashboard:login')}?next=%2Fdashboard%2Foperator-documents%2F{document.pk}%2F",
            fetch_redirect_response=False,
        )

    def test_listing_image_upload_is_validated_and_served_only_to_admins(self):
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization)
        image_data = BytesIO()
        Image.new("RGB", (4, 4), color="green").save(image_data, format="PNG")
        upload = SimpleUploadedFile("cover.png", image_data.getvalue(), content_type="image/png")

        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("dashboard:listing-image-upload", args=[listing.pk]),
                {"image": upload, "alt_text": "Forest trail"},
            )
            self.assertRedirects(response, reverse("dashboard:listing-detail", args=[listing.pk]))
            stored_image = listing.images.get()
            image_url = reverse("dashboard:listing-image", args=[stored_image.pk])
            admin_response = self.client.get(image_url)
            self.assertEqual(admin_response.status_code, 200)
            self.assertEqual(admin_response["X-Content-Type-Options"], "nosniff")
            self.assertTrue(b"".join(admin_response.streaming_content).startswith(b"\x89PNG"))

            anonymous_response = Client().get(image_url)
            self.assertEqual(anonymous_response.status_code, 302)

    def test_listing_image_rejects_non_image_upload(self):
        _owner, organization = self.make_operator()
        listing = self.make_listing(organization)
        upload = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")

        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse("dashboard:listing-image-upload", args=[listing.pk]),
                {"image": upload, "alt_text": "Invalid image"},
            )

        self.assertRedirects(response, reverse("dashboard:listing-detail", args=[listing.pk]))
        self.assertFalse(listing.images.exists())
