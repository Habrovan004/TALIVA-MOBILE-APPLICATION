from mimetypes import guess_type

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from marketplace.models import (
    Listing,
    ListingAvailability,
    ListingCategory,
    ListingDestination,
    ListingImage,
)
from operators.models import OperatorAuditLog

from .forms import (
    ListingCategoryForm,
    ListingDecisionForm,
    ListingDestinationForm,
    ListingImageUploadForm,
)
from .models import DashboardAuditLog
from .permissions import dashboard_admin_required


@dashboard_admin_required
def listings(request):
    query = request.GET.get("q", "").strip()[:120]
    status_filter = request.GET.get("status", "")[:20]
    queryset = Listing.objects.select_related(
        "organization", "organization__verification", "category"
    ).prefetch_related("destinations")
    if query:
        predicate = Q(title__icontains=query) | Q(organization__trading_name__icontains=query)
        if query.isdigit():
            predicate |= Q(pk=int(query))
        queryset = queryset.filter(predicate)
    if status_filter in Listing.Status.values:
        queryset = queryset.filter(status=status_filter)
    page_obj = Paginator(queryset.order_by("-created_at"), 25).get_page(request.GET.get("page"))
    return render(
        request,
        "dashboard/listings.html",
        {"page_obj": page_obj, "q": query, "status": status_filter, "status_choices": Listing.Status.choices},
    )


@dashboard_admin_required
def listing_detail(request, listing_id):
    listing = get_object_or_404(
        Listing.objects.select_related("organization", "organization__verification", "category")
        .prefetch_related("destinations", "images"),
        pk=listing_id,
    )
    availability = Paginator(
        ListingAvailability.objects.filter(listing=listing).order_by("start_date"), 25
    ).get_page(request.GET.get("availability_page"))
    return render(
        request,
        "dashboard/listing_detail.html",
        {
            "listing": listing,
            "availability": availability,
            "decision_form": ListingDecisionForm(initial={"status": listing.status}),
            "image_form": ListingImageUploadForm(),
        },
    )


@dashboard_admin_required
@require_POST
def listing_decision(request, listing_id):
    listing = get_object_or_404(Listing.objects.select_related("organization"), pk=listing_id)
    form = ListingDecisionForm(request.POST)
    if form.is_valid():
        previous_status = listing.status
        listing.status = form.cleaned_data["status"]
        try:
            listing.save(update_fields=["status", "updated_at"])
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            OperatorAuditLog.objects.create(
                organization=listing.organization,
                action="listing_status_changed",
                actor=request.user,
                details={
                    "listing_id": listing.pk,
                    "listing_title": listing.title,
                    "previous_status": previous_status,
                    "new_status": listing.status,
                    "reason": form.cleaned_data["reason"],
                },
            )
            messages.success(request, f"Listing status changed to {listing.get_status_display()}.")
    else:
        messages.error(request, "Choose a valid listing status and provide a reason.")
    return redirect("dashboard:listing-detail", listing_id=listing.pk)


@dashboard_admin_required
@require_POST
def listing_image_upload(request, listing_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    form = ListingImageUploadForm(request.POST, request.FILES)
    if form.is_valid():
        position = (listing.images.order_by("-position").values_list("position", flat=True).first() or 0) + 1
        image = ListingImage.objects.create(
            listing=listing,
            image=form.cleaned_data["image"],
            alt_text=form.cleaned_data["alt_text"],
            position=position,
        )
        DashboardAuditLog.objects.create(
            actor=request.user,
            action="listing_image_added",
            target_type="listing",
            target_id=str(listing.pk),
            details={"image_id": image.pk, "file_name": image.image.name.rsplit("/", 1)[-1]},
        )
        messages.success(request, "Listing image uploaded.")
    else:
        messages.error(request, "Check the image format and size (JPEG, PNG, or WebP up to 5 MB).")
    return redirect("dashboard:listing-detail", listing_id=listing.pk)


@dashboard_admin_required
@require_POST
def listing_image_delete(request, listing_id, image_id):
    listing = get_object_or_404(Listing, pk=listing_id)
    image = get_object_or_404(ListingImage, pk=image_id, listing=listing)
    file_name = image.image.name.rsplit("/", 1)[-1]
    image.delete()
    DashboardAuditLog.objects.create(
        actor=request.user,
        action="listing_image_removed",
        target_type="listing",
        target_id=str(listing.pk),
        details={"image_id": image_id, "file_name": file_name},
    )
    messages.success(request, "Listing image removed.")
    return redirect("dashboard:listing-detail", listing_id=listing.pk)


@dashboard_admin_required
def listing_image(request, image_id):
    image = get_object_or_404(
        ListingImage.objects.select_related("listing__organization__verification"), pk=image_id
    )
    if not image.image:
        raise Http404
    try:
        stream = image.image.open("rb")
    except (OSError, ValueError) as exc:
        raise Http404 from exc
    content_type = guess_type(image.image.name)[0] or "application/octet-stream"
    response = FileResponse(stream, content_type=content_type)
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


def _record_marketplace_audit(actor, action, target_type, target_id, details):
    DashboardAuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        details=details,
    )


@dashboard_admin_required
def destinations(request):
    form = ListingDestinationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        destination = form.save()
        _record_marketplace_audit(request.user, "destination_created", "destination", destination.pk, {"name": destination.name})
        messages.success(request, "Destination created.")
        return redirect("dashboard:destinations")
    query = request.GET.get("q", "").strip()[:120]
    queryset = ListingDestination.objects.annotate(listing_count=Count("listings", distinct=True))
    if query:
        queryset = queryset.filter(Q(name__icontains=query) | Q(region__icontains=query) | Q(country__icontains=query))
    page_obj = Paginator(queryset.order_by("country", "region", "name"), 25).get_page(request.GET.get("page"))
    return render(request, "dashboard/destinations.html", {"form": form, "page_obj": page_obj, "q": query})


@dashboard_admin_required
def destination_edit(request, destination_id):
    destination = get_object_or_404(ListingDestination, pk=destination_id)
    form = ListingDestinationForm(request.POST or None, instance=destination)
    if request.method == "POST" and form.is_valid():
        destination = form.save()
        _record_marketplace_audit(request.user, "destination_updated", "destination", destination.pk, {"name": destination.name})
        messages.success(request, "Destination updated.")
        return redirect("dashboard:destinations")
    return render(request, "dashboard/destination_form.html", {"form": form, "destination": destination})


@dashboard_admin_required
def categories(request):
    form = ListingCategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        _record_marketplace_audit(request.user, "category_created", "category", category.pk, {"name": category.name})
        messages.success(request, "Category created.")
        return redirect("dashboard:categories")
    query = request.GET.get("q", "").strip()[:120]
    queryset = ListingCategory.objects.annotate(listing_count=Count("listings", distinct=True))
    if query:
        queryset = queryset.filter(Q(name__icontains=query) | Q(slug__icontains=query))
    page_obj = Paginator(queryset.order_by("name"), 25).get_page(request.GET.get("page"))
    return render(request, "dashboard/categories.html", {"form": form, "page_obj": page_obj, "q": query})


@dashboard_admin_required
def category_edit(request, category_id):
    category = get_object_or_404(ListingCategory, pk=category_id)
    form = ListingCategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        _record_marketplace_audit(request.user, "category_updated", "category", category.pk, {"name": category.name, "is_active": category.is_active})
        messages.success(request, "Category updated.")
        return redirect("dashboard:categories")
    return render(request, "dashboard/category_form.html", {"form": form, "category": category})
