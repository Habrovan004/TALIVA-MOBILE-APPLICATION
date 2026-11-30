from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db import DatabaseError, connection
from django.db.models import CharField, F, Value
from django.shortcuts import render

from bookings.models import Booking
from marketplace.models import Listing
from operators.models import OperatorApplication, OperatorVerification

from .permissions import dashboard_admin_required


@dashboard_admin_required
def system_overview(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        database_status = "Connected"
        database_ok = True
    except DatabaseError:
        database_status = "Unavailable"
        database_ok = False

    backend = settings.EMAIL_BACKEND
    if backend.endswith("smtp.EmailBackend"):
        email_status = "SMTP configured"
    elif backend.endswith("console.EmailBackend"):
        email_status = "Development console backend"
    else:
        email_status = "Email backend configured"

    try:
        operational_metrics = {
            "user_count": get_user_model().objects.count(),
            "pending_applications": OperatorApplication.objects.filter(status="pending").count(),
            "pending_verifications": OperatorVerification.objects.filter(status="pending").count(),
            "pending_bookings": Booking.objects.filter(status=Booking.Status.PENDING).count(),
            "draft_listings": Listing.objects.filter(status=Listing.Status.DRAFT).count(),
        }
    except DatabaseError:
        operational_metrics = {
            "user_count": None,
            "pending_applications": None,
            "pending_verifications": None,
            "pending_bookings": None,
            "draft_listings": None,
        }

    return render(
        request,
        "dashboard/system.html",
        {
            "database_status": database_status,
            "database_ok": database_ok,
            "email_status": email_status,
            **operational_metrics,
        },
    )


@dashboard_admin_required
def notifications(request):
    applications = OperatorApplication.objects.filter(status="pending").order_by().annotate(
        event_time=F("submitted_at"),
        event_type=Value("Operator application awaiting review", output_field=CharField()),
        description=F("organization__trading_name"),
        organization_ref=F("organization_id"),
    ).values("event_time", "event_type", "description", "organization_ref")
    verifications = OperatorVerification.objects.filter(status="pending").order_by().annotate(
        event_time=F("created_at"),
        event_type=Value("Operator verification awaiting review", output_field=CharField()),
        description=F("organization__trading_name"),
        organization_ref=F("organization_id"),
    ).values("event_time", "event_type", "description", "organization_ref")
    event_page = Paginator(
        applications.union(verifications, all=True).order_by("-event_time"), 50
    ).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/notifications.html",
        {"event_page": event_page},
    )
