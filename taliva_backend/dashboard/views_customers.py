from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import AccountStatusAuditLog, UserProfile
from accounts.services import set_account_active
from bookings.models import Booking

from .forms import SearchFilterForm
from .permissions import dashboard_admin_required


@dashboard_admin_required
def customers(request):
    form = SearchFilterForm(request.GET)
    queryset = User.objects.filter(profile__role=UserProfile.Role.CUSTOMER).select_related("profile")
    if form.is_valid():
        query = form.cleaned_data["q"].strip()
        status_filter = form.cleaned_data["status"]
        if query:
            predicates = Q(email__icontains=query) | Q(username__icontains=query)
            predicates |= Q(first_name__icontains=query) | Q(last_name__icontains=query)
            if query.isdigit():
                predicates |= Q(pk=int(query))
            queryset = queryset.filter(predicates)
        if status_filter == "active":
            queryset = queryset.filter(is_active=True)
        elif status_filter == "inactive":
            queryset = queryset.filter(is_active=False)
    page_obj = Paginator(queryset.order_by("-date_joined"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/customers.html",
        {"form": form, "page_obj": page_obj, "status_choices": [("", "All statuses"), ("active", "Active"), ("inactive", "Inactive")]},
    )


@dashboard_admin_required
def customer_detail(request, customer_id):
    customer = get_object_or_404(
        User.objects.select_related("profile"),
        pk=customer_id,
        profile__role=UserProfile.Role.CUSTOMER,
    )
    bookings = Booking.objects.filter(customer=customer).select_related(
        "listing", "listing__organization", "availability"
    )
    booking_page = Paginator(bookings, 10).get_page(request.GET.get("bookings_page"))
    audit_page = Paginator(
        AccountStatusAuditLog.objects.filter(user=customer).select_related("changed_by"), 10
    ).get_page(request.GET.get("audit_page"))
    return render(
        request,
        "dashboard/customer_detail.html",
        {"customer": customer, "booking_page": booking_page, "audit_page": audit_page},
    )


@dashboard_admin_required
@require_POST
def customer_status(request, customer_id):
    customer = get_object_or_404(
        User.objects.select_related("profile"),
        pk=customer_id,
        profile__role=UserProfile.Role.CUSTOMER,
    )
    if customer.pk == request.user.pk:
        raise PermissionDenied("You cannot change your own account status here.")
    target = request.POST.get("active")
    active = target == "true"
    reason = request.POST.get("reason", "").strip()
    if target not in {"true", "false"} or not reason:
        messages.error(request, "Choose an account status and provide a reason.")
        return redirect("dashboard:customer-detail", customer_id=customer.pk)
    try:
        set_account_active(user_id=customer.pk, active=active, actor=request.user, reason=reason)
    except (ValidationError, PermissionDenied) as exc:
        messages.error(request, exc.messages[0] if isinstance(exc, ValidationError) else str(exc))
    else:
        messages.success(request, f"Customer account {'activated' if active else 'deactivated'}.")
    return redirect("dashboard:customer-detail", customer_id=customer.pk)
