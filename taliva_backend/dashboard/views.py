from datetime import datetime

from django.contrib.auth import logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from accounts.throttling import LoginAttemptThrottle
from bookings.models import Booking
from marketplace.models import Listing
from operators.models import OperatorApplication, OperatorOrganization, OperatorVerification

from .permissions import dashboard_admin_required, is_dashboard_admin


class DashboardAuthenticationForm(AuthenticationForm):
    def clean(self):
        if self.request and not LoginAttemptThrottle().allow_request(self.request, view=None):
            raise ValidationError("Too many sign-in attempts. Try again shortly.")
        return super().clean()

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not is_dashboard_admin(user):
            raise self.get_invalid_login_error()


class DashboardLoginView(LoginView):
    template_name = "dashboard/login.html"
    authentication_form = DashboardAuthenticationForm
    redirect_authenticated_user = True
    next_page = reverse_lazy("dashboard:overview")


def _month_starts(count=6):
    today = timezone.localdate()
    year, month = today.year, today.month
    months = []
    for offset in reversed(range(count)):
        month_index = year * 12 + month - 1 - offset
        month_year, month_zero = divmod(month_index, 12)
        months.append(datetime(month_year, month_zero + 1, 1, tzinfo=timezone.get_current_timezone()))
    return months


def _monthly_counts(queryset, date_field):
    rows = queryset.annotate(month=TruncMonth(date_field)).values("month").annotate(total=Count("pk"))
    return {row["month"].strftime("%Y-%m"): row["total"] for row in rows if row["month"]}


def _monthly_series(queryset, date_field, months):
    values = _monthly_counts(queryset, date_field)
    return [
        {"label": month.strftime("%b %Y"), "value": values.get(month.strftime("%Y-%m"), 0)}
        for month in months
    ]


@dashboard_admin_required
def overview(request):
    months = _month_starts()
    month_start = months[0]
    now = timezone.now()

    customers = UserProfile.objects.filter(role=UserProfile.Role.CUSTOMER)
    organizations = OperatorOrganization.objects.all()
    bookings = Booking.objects.all()

    booking_statuses = list(
        bookings.values("status").annotate(total=Count("pk")).order_by("status")
    )
    payment_statuses = list(
        bookings.values("payment_status").annotate(total=Count("pk")).order_by("payment_status")
    )

    booking_trend = _monthly_series(
        bookings.filter(created_at__gte=month_start, created_at__lte=now), "created_at", months
    )
    customer_trend = _monthly_series(
        customers.filter(created_at__gte=month_start, created_at__lte=now), "created_at", months
    )
    operator_trend = _monthly_series(
        organizations.filter(created_at__gte=month_start, created_at__lte=now),
        "created_at",
        months,
    )

    context = {
        "stats": {
            "customers": customers.count(),
            "organizations": organizations.count(),
            "pending_applications": OperatorApplication.objects.filter(
                status=OperatorApplication.Status.PENDING
            ).count(),
            "verified_operators": OperatorVerification.objects.filter(
                status=OperatorVerification.Status.APPROVED
            ).count(),
            "published_listings": Listing.objects.filter(
                status=Listing.Status.PUBLISHED,
                organization__status=OperatorOrganization.Status.ACTIVE,
                organization__verification__status=OperatorVerification.Status.APPROVED,
            ).count(),
            "bookings": bookings.count(),
            "pending_bookings": bookings.filter(status=Booking.Status.PENDING).count(),
            "accepted_bookings": bookings.filter(status=Booking.Status.ACCEPTED).count(),
            "completed_bookings": bookings.filter(status=Booking.Status.COMPLETED).count(),
        },
        "booking_statuses": booking_statuses,
        "payment_statuses": payment_statuses,
        "booking_trend": booking_trend,
        "customer_trend": customer_trend,
        "operator_trend": operator_trend,
        "max_booking_trend": max((item["value"] for item in booking_trend), default=0) or 1,
        "max_customer_trend": max((item["value"] for item in customer_trend), default=0) or 1,
        "max_operator_trend": max((item["value"] for item in operator_trend), default=0) or 1,
        "pending_notification_count": OperatorApplication.objects.filter(
            status=OperatorApplication.Status.PENDING
        ).count(),
    }
    return render(request, "dashboard/overview.html", context)


@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect("dashboard:login")

