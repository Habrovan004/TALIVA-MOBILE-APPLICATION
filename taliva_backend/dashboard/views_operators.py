from os.path import basename

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from bookings.models import Booking
from marketplace.models import Listing
from operators.models import (
    OperatorAuditLog,
    OperatorDocument,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)
from operators.services import (
    review_operator_application,
    review_operator_verification,
    set_organization_suspended,
)

from .forms import OperatorApplicationDecisionForm, OrganizationStatusForm, VerificationDecisionForm
from .permissions import dashboard_admin_required


@dashboard_admin_required
def operators(request):
    query = request.GET.get("q", "").strip()[:120]
    organization_status = request.GET.get("status", "")[:20]
    verification_status = request.GET.get("verification", "")[:20]
    queryset = OperatorOrganization.objects.select_related("verification", "application")
    if query:
        predicate = (
            Q(legal_name__icontains=query)
            | Q(trading_name__icontains=query)
            | Q(email__icontains=query)
            | Q(region__icontains=query)
        )
        if query.isdigit():
            predicate |= Q(pk=int(query))
        queryset = queryset.filter(predicate)
    if organization_status in OperatorOrganization.Status.values:
        queryset = queryset.filter(status=organization_status)
    if verification_status in OperatorVerification.Status.values:
        queryset = queryset.filter(verification__status=verification_status)
    page_obj = Paginator(queryset.order_by("-created_at"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/operators.html",
        {
            "page_obj": page_obj,
            "q": query,
            "status": organization_status,
            "verification": verification_status,
            "organization_statuses": OperatorOrganization.Status.choices,
            "verification_statuses": OperatorVerification.Status.choices,
        },
    )


@dashboard_admin_required
def operator_detail(request, organization_id):
    organization = get_object_or_404(
        OperatorOrganization.objects.select_related("application", "verification"),
        pk=organization_id,
    )
    documents = OperatorDocument.objects.filter(organization=organization).select_related(
        "uploaded_by", "reviewed_by"
    ).order_by("-created_at")
    members = OperatorMembership.objects.filter(organization=organization).select_related("user").order_by("role", "user__email")
    listings = Listing.objects.filter(organization=organization).select_related("category")
    bookings = Booking.objects.filter(listing__organization=organization).select_related(
        "customer", "listing", "availability"
    )
    audit_page = Paginator(
        OperatorAuditLog.objects.filter(organization=organization).select_related("actor"), 20
    ).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/operator_detail.html",
        {
            "organization": organization,
            "documents": Paginator(documents, 10).get_page(request.GET.get("page")),
            "members": Paginator(members, 20).get_page(request.GET.get("page")),
            "listings": Paginator(listings, 10).get_page(request.GET.get("page")),
            "bookings": Paginator(bookings, 10).get_page(request.GET.get("page")),
            "audit_page": audit_page,
            "application_form": OperatorApplicationDecisionForm(),
            "verification_form": VerificationDecisionForm(),
            "status_form": OrganizationStatusForm(),
        },
    )


@dashboard_admin_required
@require_POST
def application_review(request, organization_id):
    organization = get_object_or_404(OperatorOrganization, pk=organization_id)
    if not hasattr(organization, "application"):
        raise Http404
    form = OperatorApplicationDecisionForm(request.POST)
    if form.is_valid():
        try:
            review_operator_application(
                application_id=organization.application.pk,
                decision=form.cleaned_data["decision"],
                review_notes=form.cleaned_data["reason"],
                actor=request.user,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        else:
            messages.success(request, "Operator application decision recorded.")
    else:
        messages.error(request, "Please correct the application review form.")
    return redirect("dashboard:operator-detail", organization_id=organization.pk)


@dashboard_admin_required
@require_POST
def verification_review(request, organization_id):
    organization = get_object_or_404(OperatorOrganization, pk=organization_id)
    form = VerificationDecisionForm(request.POST)
    if form.is_valid():
        try:
            review_operator_verification(
                organization_id=organization.pk,
                decision=form.cleaned_data["decision"],
                notes=form.cleaned_data["reason"],
                actor=request.user,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        else:
            messages.success(request, "Operator verification decision recorded.")
    else:
        messages.error(request, "Please correct the verification review form.")
    return redirect("dashboard:operator-detail", organization_id=organization.pk)


@dashboard_admin_required
@require_POST
def organization_status(request, organization_id):
    organization = get_object_or_404(OperatorOrganization, pk=organization_id)
    suspended = request.POST.get("suspended") == "true"
    form = OrganizationStatusForm(request.POST)
    if not form.is_valid() or request.POST.get("suspended") not in {"true", "false"}:
        messages.error(request, "Provide a reason and choose a valid organization action.")
    else:
        try:
            set_organization_suspended(
                organization_id=organization.pk,
                suspended=suspended,
                reason=form.cleaned_data["reason"],
                actor=request.user,
            )
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        else:
            messages.success(request, "Organization status updated.")
    return redirect("dashboard:operator-detail", organization_id=organization.pk)


@dashboard_admin_required
def operator_document(request, document_id):
    document = get_object_or_404(OperatorDocument, pk=document_id)
    if not document.file:
        raise Http404
    try:
        stream = document.file.open("rb")
    except (OSError, ValueError) as exc:
        raise Http404 from exc
    response = FileResponse(stream, as_attachment=True, filename=basename(document.file.name))
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
