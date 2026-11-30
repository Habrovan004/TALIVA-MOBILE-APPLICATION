from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from rest_framework.exceptions import APIException
from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied

from bookings.models import Booking
from bookings.services import transition_booking
from operators.models import OperatorOrganization

from .forms import BookingTransitionForm, DateRangeFilterForm
from .permissions import dashboard_admin_required

TRANSITIONS = {
    Booking.Status.PENDING: [Booking.Status.ACCEPTED, Booking.Status.REJECTED, Booking.Status.CANCELLED],
    Booking.Status.ACCEPTED: [Booking.Status.COMPLETED, Booking.Status.CANCELLED],
}


@dashboard_admin_required
def bookings(request):
    query = request.GET.get("q", "").strip()[:120]
    status_filter = request.GET.get("status", "")[:20]
    payment_filter = request.GET.get("payment", "")[:20]
    operator_id = request.GET.get("operator", "")[:20]
    customer_query = request.GET.get("customer", "").strip()[:120]
    date_form = DateRangeFilterForm(
        {"from_date": request.GET.get("from_date", ""), "to_date": request.GET.get("to_date", "")}
    )
    dates_valid = date_form.is_valid()
    start = date_form.cleaned_data.get("from_date") if dates_valid else None
    end = date_form.cleaned_data.get("to_date") if dates_valid else None
    queryset = Booking.objects.select_related(
        "customer", "listing", "listing__organization", "availability"
    )
    if query:
        predicate = (
            Q(customer__email__icontains=query)
            | Q(customer__first_name__icontains=query)
            | Q(customer__last_name__icontains=query)
            | Q(listing__title__icontains=query)
            | Q(listing__organization__trading_name__icontains=query)
        )
        if query.isdigit():
            predicate |= Q(pk=int(query))
        queryset = queryset.filter(predicate)
    if customer_query:
        customer_filter = Q(customer__email__icontains=customer_query) | Q(
            customer__first_name__icontains=customer_query
        ) | Q(customer__last_name__icontains=customer_query)
        if customer_query.isdigit():
            customer_filter |= Q(customer_id=int(customer_query))
        queryset = queryset.filter(customer_filter)
    if status_filter in Booking.Status.values:
        queryset = queryset.filter(status=status_filter)
    if payment_filter in Booking.PaymentStatus.values:
        queryset = queryset.filter(payment_status=payment_filter)
    if operator_id.isdigit():
        queryset = queryset.filter(listing__organization_id=int(operator_id))
    if start:
        queryset = queryset.filter(created_at__date__gte=start)
    if end:
        queryset = queryset.filter(created_at__date__lte=end)
    page_obj = Paginator(queryset.order_by("-created_at"), 25).get_page(request.GET.get("page"))
    organizations = OperatorOrganization.objects.order_by("trading_name").values("pk", "trading_name")
    return render(
        request,
        "dashboard/bookings.html",
        {
            "page_obj": page_obj,
            "q": query,
            "status": status_filter,
            "payment": payment_filter,
            "operator": operator_id,
            "from_date": request.GET.get("from_date", ""),
            "to_date": request.GET.get("to_date", ""),
            "customer": customer_query,
            "date_form": date_form,
            "date_filter_error": not dates_valid,
            "status_choices": Booking.Status.choices,
            "payment_choices": Booking.PaymentStatus.choices,
            "organizations": organizations,
        },
    )


@dashboard_admin_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related(
            "customer", "customer__profile", "listing", "listing__organization", "availability"
        ).prefetch_related("participants", "status_history__actor"),
        pk=booking_id,
    )
    allowed = TRANSITIONS.get(booking.status, [])
    return render(
        request,
        "dashboard/booking_detail.html",
        {
            "booking": booking,
            "transition_form": BookingTransitionForm(allowed_statuses=allowed),
            "allowed_transitions": allowed,
        },
    )


@dashboard_admin_required
@require_POST
def booking_transition(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    allowed = TRANSITIONS.get(booking.status, [])
    form = BookingTransitionForm(request.POST, allowed_statuses=allowed)
    if not form.is_valid():
        messages.error(request, "Select an allowed transition and provide any required reason.")
    else:
        try:
            transition_booking(
                booking.pk,
                form.cleaned_data["status"],
                request.user,
                form.cleaned_data["reason"],
            )
        except (APIException, DRFPermissionDenied, ValidationError) as exc:
            messages.error(request, str(getattr(exc, "detail", exc)))
        else:
            messages.success(request, "Booking status updated and history recorded.")
    return redirect("dashboard:booking-detail", booking_id=booking.pk)
