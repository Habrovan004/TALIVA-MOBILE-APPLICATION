import json

from django.core.paginator import Paginator
from django.db.models import Case, CharField, F, Q, Value, When
from django.db.models.functions import Cast, Coalesce, Concat
from django.shortcuts import render

from accounts.models import AccountStatusAuditLog, RoleChangeAuditLog
from bookings.models import BookingStatusHistory
from operators.models import OperatorAuditLog

from .forms import DateRangeFilterForm
from .models import DashboardAuditLog, UserDeletionAuditLog
from .permissions import dashboard_admin_required

SOURCE_LABELS = {
    "account": "Account status",
    "role": "Role change",
    "operator": "Operator activity",
    "booking": "Booking status",
    "dashboard": "Dashboard activity",
    "user_deletion": "Permanent user deletion",
}

ACTION_LABELS = {
    "operator_application_reviewed": "Operator application reviewed",
    "operator_verification_reviewed": "Operator verification reviewed",
    "organization_suspended": "Organization suspended",
    "organization_reactivated": "Organization reactivated",
    "listing_status_changed": "Listing publication status changed",
    "listing_image_added": "Listing image added",
    "listing_image_removed": "Listing image removed",
    "destination_created": "Destination created",
    "destination_updated": "Destination updated",
    "category_created": "Category created",
    "category_updated": "Category updated",
    "user_permanently_deleted": "User permanently deleted",
}


def _format_detail(value):
    if not value:
        return ""
    try:
        details = json.loads(value)
    except (TypeError, ValueError):
        return str(value)
    if not isinstance(details, dict):
        return str(value)
    labels = {
        "decision": "Decision",
        "reason": "Reason",
        "review_notes": "Review notes",
        "notes": "Notes",
        "name": "Name",
        "previous_organization_status": "Previous organization status",
        "previous_verification_status": "Previous verification status",
        "restored_verification_status": "Restored verification status",
        "application_id": "Application reference",
    }
    return " · ".join(
        f"{labels.get(key, key.replace('_', ' ').capitalize())}: {item}"
        for key, item in details.items()
        if item not in (None, "", [], {})
    )


@dashboard_admin_required
def audit_logs(request):
    query = request.GET.get("q", "").strip()[:120]
    source = request.GET.get("source", "")[:20]
    if source not in SOURCE_LABELS:
        source = ""
    activity = request.GET.get("activity", "")[:100]
    date_form = DateRangeFilterForm(
        {"from_date": request.GET.get("from_date", ""), "to_date": request.GET.get("to_date", "")}
    )
    dates_valid = date_form.is_valid()
    start = date_form.cleaned_data.get("from_date") if dates_valid else None
    end = date_form.cleaned_data.get("to_date") if dates_valid else None

    sources = []
    if not source or source == "account":
        rows = AccountStatusAuditLog.objects.all()
        if start:
            rows = rows.filter(changed_at__date__gte=start)
        if end:
            rows = rows.filter(changed_at__date__lte=end)
        if query:
            rows = rows.filter(
                Q(user__email__icontains=query)
                | Q(changed_by__email__icontains=query)
                | Q(reason__icontains=query)
            )
        if activity:
            if activity == "activated":
                rows = rows.filter(new_active=True)
            elif activity == "deactivated":
                rows = rows.filter(new_active=False)
            else:
                rows = rows.none()
        sources.append(
            rows.order_by().annotate(
                record_source=Value("account", output_field=CharField()),
                event_time=F("changed_at"),
                display_actor=F("changed_by__email"),
                display_subject=F("user__email"),
                display_action=Case(
                    When(new_active=True, then=Value("Account activated")),
                    default=Value("Account deactivated"),
                    output_field=CharField(),
                ),
                display_detail=Concat(Value("Reason: "), F("reason"), output_field=CharField()),
                record_target=Cast(F("user_id"), CharField()),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    if not source or source == "role":
        rows = RoleChangeAuditLog.objects.all()
        if start:
            rows = rows.filter(changed_at__date__gte=start)
        if end:
            rows = rows.filter(changed_at__date__lte=end)
        if query:
            rows = rows.filter(
                Q(user__email__icontains=query)
                | Q(changed_by__email__icontains=query)
                | Q(reason__icontains=query)
                | Q(previous_role__icontains=query)
                | Q(new_role__icontains=query)
            )
        if activity and activity != "role_changed":
            rows = rows.none()
        sources.append(
            rows.order_by().annotate(
                record_source=Value("role", output_field=CharField()),
                event_time=F("changed_at"),
                display_actor=F("changed_by__email"),
                display_subject=F("user__email"),
                display_action=Value("Role changed", output_field=CharField()),
                display_detail=Concat(
                    F("previous_role"), Value(" → "), F("new_role"), Value(" · "), F("reason"),
                    output_field=CharField(),
                ),
                record_target=Cast(F("user_id"), CharField()),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    if not source or source == "operator":
        rows = OperatorAuditLog.objects.select_related("organization", "actor")
        if start:
            rows = rows.filter(created_at__date__gte=start)
        if end:
            rows = rows.filter(created_at__date__lte=end)
        if query:
            rows = rows.annotate(search_details=Cast("details", CharField()))
            rows = rows.filter(
                Q(organization__trading_name__icontains=query)
                | Q(actor__email__icontains=query)
                | Q(action__icontains=query)
                | Q(search_details__icontains=query)
            )
        if activity:
            rows = rows.filter(action__icontains=activity)
        sources.append(
            rows.order_by().annotate(
                record_source=Value("operator", output_field=CharField()),
                event_time=F("created_at"),
                display_actor=F("actor__email"),
                display_subject=F("organization__trading_name"),
                display_action=F("action"),
                display_detail=Cast(F("details"), CharField()),
                record_target=Cast(F("organization_id"), CharField()),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    if not source or source == "booking":
        rows = BookingStatusHistory.objects.select_related("actor")
        if start:
            rows = rows.filter(created_at__date__gte=start)
        if end:
            rows = rows.filter(created_at__date__lte=end)
        if query:
            query_filter = Q(reason__icontains=query) | Q(new_status__icontains=query) | Q(
                actor__email__icontains=query
            )
            if query.isdigit():
                query_filter |= Q(booking_id=int(query))
            rows = rows.filter(query_filter)
        if activity:
            rows = rows.filter(new_status__icontains=activity)
        sources.append(
            rows.order_by().annotate(
                record_source=Value("booking", output_field=CharField()),
                event_time=F("created_at"),
                display_actor=Coalesce(F("actor__email"), Value("System"), output_field=CharField()),
                display_subject=Concat(Value("Booking #"), Cast(F("booking_id"), CharField()), output_field=CharField()),
                display_action=Concat(F("previous_status"), Value(" → "), F("new_status"), output_field=CharField()),
                display_detail=F("reason"),
                record_target=Cast(F("booking_id"), CharField()),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    if not source or source == "dashboard":
        rows = DashboardAuditLog.objects.all()
        if start:
            rows = rows.filter(created_at__date__gte=start)
        if end:
            rows = rows.filter(created_at__date__lte=end)
        if query:
            rows = rows.annotate(search_details=Cast("details", CharField()))
            rows = rows.filter(
                Q(actor__email__icontains=query)
                | Q(action__icontains=query)
                | Q(target_type__icontains=query)
                | Q(target_id__icontains=query)
                | Q(search_details__icontains=query)
            )
        if activity:
            rows = rows.filter(action__icontains=activity)
        sources.append(
            rows.order_by().annotate(
                record_source=Value("dashboard", output_field=CharField()),
                event_time=F("created_at"),
                display_actor=F("actor__email"),
                display_subject=Concat(F("target_type"), Value(" #"), F("target_id"), output_field=CharField()),
                display_action=F("action"),
                display_detail=Cast(F("details"), CharField()),
                record_target=F("target_id"),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    if not source or source == "user_deletion":
        rows = UserDeletionAuditLog.objects.all()
        if start:
            rows = rows.filter(deleted_at__date__gte=start)
        if end:
            rows = rows.filter(deleted_at__date__lte=end)
        if query:
            query_filter = (
                Q(deleted_email__icontains=query)
                | Q(actor_email__icontains=query)
                | Q(reason__icontains=query)
                | Q(deleted_role__icontains=query)
            )
            if query.isdigit():
                query_filter |= Q(deleted_user_id=int(query))
            rows = rows.filter(query_filter)
        if activity and activity != "user_permanently_deleted":
            rows = rows.none()
        sources.append(
            rows.order_by().annotate(
                record_source=Value("user_deletion", output_field=CharField()),
                event_time=F("deleted_at"),
                display_actor=F("actor_email"),
                display_subject=Concat(
                    F("deleted_email"), Value(" (#"), Cast(F("deleted_user_id"), CharField()),
                    Value(")"), output_field=CharField(),
                ),
                display_action=Value("user_permanently_deleted", output_field=CharField()),
                display_detail=Concat(
                    Value("Role: "), F("deleted_role"), Value(" · Reason: "), F("reason"),
                    output_field=CharField(),
                ),
                record_target=Cast(F("deleted_user_id"), CharField()),
                record_id=Cast(F("pk"), CharField()),
            ).values("record_source", "event_time", "display_actor", "display_subject", "display_action", "display_detail", "record_target", "record_id")
        )

    events = sources[0]
    if len(sources) > 1:
        events = events.union(*sources[1:], all=True)
    events = events.order_by("-event_time", "-record_source", "-record_id")
    page_obj = Paginator(events, 50).get_page(request.GET.get("page"))
    # Convert only the current page to display-ready values; history remains
    # immutable and the database query remains limited to one paginated slice.
    for event in page_obj.object_list:
        event["display_type"] = SOURCE_LABELS.get(event["record_source"], "Activity")
        event["display_actor"] = event["display_actor"] or "System"
        event["display_subject"] = event["display_subject"] or "Record unavailable"
        event["display_action"] = ACTION_LABELS.get(
            event["display_action"], event["display_action"].replace("_", " ").capitalize()
        )
        event["display_detail"] = _format_detail(event["display_detail"])
    activity_choices = [
        ("activated", "Account activated"),
        ("deactivated", "Account deactivated"),
        ("role_changed", "Role changed"),
        ("operator_application", "Operator applications"),
        ("operator_verification", "Operator verification"),
        ("organization_suspended", "Organization suspension"),
        ("listing_status", "Listing decisions"),
        ("user_permanently_deleted", "Permanent user deletions"),
    ]
    return render(
        request,
        "dashboard/audit_logs.html",
        {
            "page_obj": page_obj,
            "q": query,
            "source": source,
            "activity": activity,
            "from_date": request.GET.get("from_date", ""),
            "to_date": request.GET.get("to_date", ""),
            "date_filter_error": not dates_valid,
            "source_choices": [(key, label) for key, label in SOURCE_LABELS.items()],
            "activity_choices": activity_choices,
        },
    )
