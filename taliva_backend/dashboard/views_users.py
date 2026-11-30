from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.activation_email import send_activation_email
from accounts.models import AccountStatusAuditLog, RoleChangeAuditLog, UserProfile
from accounts.services import send_password_reset_email
from bookings.models import Booking
from dashboard.models import DashboardAuditLog
from operators.models import OperatorApplication

from .forms import (
    DashboardUserActionForm,
    DashboardUserCreateForm,
    DashboardUserEditForm,
    DashboardUserFilterForm,
    PermanentUserDeletionForm,
)
from .permissions import dashboard_admin_required
from .services_users import (
    change_dashboard_user_status,
    create_dashboard_user,
    permanently_delete_dashboard_user,
    update_dashboard_user,
    user_deletion_blockers,
)


def _user_queryset():
    return User.objects.filter(Q(profile__isnull=False) | Q(is_superuser=True)).select_related("profile")


def _is_privileged_account(user):
    return user.is_superuser or user.profile.role == UserProfile.Role.ADMIN


def _record_email_attempt(*, actor, user, action, sent, reason):
    DashboardAuditLog.objects.create(
        actor=actor,
        action=action,
        target_type="user",
        target_id=str(user.pk),
        details={"email_sent": sent, "reason": reason.strip()},
    )


@dashboard_admin_required
def users(request):
    form = DashboardUserFilterForm(request.GET)
    queryset = _user_queryset().prefetch_related("operator_applications__organization")
    if form.is_valid():
        query = form.cleaned_data["q"].strip()
        role = form.cleaned_data["role"]
        status_filter = form.cleaned_data["status"]
        if query:
            lookup = (
                Q(email__icontains=query)
                | Q(username__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
            )
            if query.isdigit():
                lookup |= Q(pk=int(query))
            queryset = queryset.filter(lookup)
        if role == UserProfile.Role.ADMIN:
            queryset = queryset.filter(Q(profile__role=role) | Q(is_superuser=True))
        elif role:
            queryset = queryset.filter(profile__role=role)
        if status_filter == "active":
            queryset = queryset.filter(is_active=True)
        elif status_filter == "inactive":
            queryset = queryset.filter(is_active=False)
    page_obj = Paginator(queryset.order_by("-date_joined", "-pk"), 25).get_page(
        request.GET.get("page")
    )
    return render(request, "dashboard/users.html", {"form": form, "page_obj": page_obj})


@dashboard_admin_required
def user_create(request):
    form = DashboardUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user, organization = create_dashboard_user(actor=request.user, data=form.cleaned_data)
        try:
            sent = send_activation_email(user)
        except Exception:
            sent = False
        _record_email_attempt(
            actor=request.user,
            user=user,
            action="user_activation_email_attempted",
            sent=sent,
            reason=form.cleaned_data["reason"],
        )
        if sent:
            messages.success(
                request,
                "Account created. Activation instructions were sent; the user can set a password after activation.",
            )
        else:
            messages.warning(
                request,
                "Account created, but the activation email could not be delivered. Review email configuration and retry.",
            )
        if organization:
            messages.info(
                request,
                "The operator application and verification are pending; no operator access was granted.",
            )
        return redirect("dashboard:user-detail", user_id=user.pk)
    return render(request, "dashboard/user_form.html", {"form": form, "creating": True})


@dashboard_admin_required
def user_detail(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    privileged = _is_privileged_account(user)
    bookings = Booking.objects.filter(customer=user).select_related(
        "listing", "availability"
    ).order_by("-created_at")[:10]
    applications = OperatorApplication.objects.filter(applicant=user).select_related(
        "organization", "organization__verification"
    ).order_by("-submitted_at")[:10]
    status_history = AccountStatusAuditLog.objects.filter(user=user).select_related(
        "changed_by"
    )[:10]
    role_history = RoleChangeAuditLog.objects.filter(user=user).select_related(
        "changed_by"
    )[:10]
    admin_history = DashboardAuditLog.objects.filter(
        target_type="user", target_id=str(user.pk)
    ).select_related("actor")[:15]
    return render(
        request,
        "dashboard/user_detail.html",
        {
            "managed_user": user,
            "privileged": privileged,
            "bookings": bookings,
            "applications": applications,
            "status_history": status_history,
            "role_history": role_history,
            "admin_history": admin_history,
            "action_form": DashboardUserActionForm(),
            "deletion_form": PermanentUserDeletionForm(),
            "deletion_blockers": user_deletion_blockers(user, request.user),
        },
    )


@dashboard_admin_required
def user_edit(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    if _is_privileged_account(user):
        raise PermissionDenied("Administrator accounts are managed through the privileged process.")
    form = DashboardUserEditForm(
        request.POST or None,
        user=user,
        initial={"email": user.email, "first_name": user.first_name, "last_name": user.last_name},
    )
    if request.method == "POST" and form.is_valid():
        try:
            user, email_changed = update_dashboard_user(
                user_id=user.pk, actor=request.user, data=form.cleaned_data
            )
        except (PermissionDenied, ValidationError) as exc:
            messages.error(request, str(exc) if isinstance(exc, PermissionDenied) else exc.messages[0])
            return redirect("dashboard:user-detail", user_id=user.pk)
        if email_changed:
            try:
                sent = send_activation_email(user)
            except Exception:
                sent = False
            _record_email_attempt(
                actor=request.user,
                user=user,
                action="user_email_verification_attempted",
                sent=sent,
                reason=form.cleaned_data["reason"],
            )
            if sent:
                messages.success(request, "Profile updated. The new email must be verified before sign-in.")
            else:
                messages.warning(request, "Profile updated, but the verification email was not delivered.")
        else:
            messages.success(request, "User profile updated.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    return render(
        request,
        "dashboard/user_form.html",
        {"form": form, "creating": False, "managed_user": user},
    )


@dashboard_admin_required
@require_POST
def user_status(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    form = DashboardUserActionForm(request.POST)
    active_value = request.POST.get("active")
    if not form.is_valid() or active_value not in {"true", "false"}:
        messages.error(request, "Choose an account status and provide a reason of at least 10 characters.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    active = active_value == "true"
    try:
        change_dashboard_user_status(
            user_id=user.pk,
            actor=request.user,
            active=active,
            reason=form.cleaned_data["reason"],
        )
    except PermissionDenied as exc:
        messages.error(request, str(exc))
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(request, f"Account {'activated' if active else 'deactivated'}.")
    return redirect("dashboard:user-detail", user_id=user.pk)


@dashboard_admin_required
@require_POST
def user_delete(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    form = PermanentUserDeletionForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Confirm the permanent deletion and provide a reason of at least 10 characters.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    deleted_id, deleted_email = user.pk, user.email
    try:
        permanently_delete_dashboard_user(
            user_id=deleted_id,
            actor=request.user,
            reason=form.cleaned_data["reason"],
        )
    except ValidationError as exc:
        for error in exc.messages:
            messages.error(request, error)
        return redirect("dashboard:user-detail", user_id=deleted_id)
    except PermissionDenied as exc:
        messages.error(request, str(exc))
        return redirect("dashboard:user-detail", user_id=deleted_id)
    messages.success(request, f"User {deleted_email} (ID {deleted_id}) was permanently deleted.")
    return redirect("dashboard:users")


@dashboard_admin_required
@require_POST
def user_password_reset(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    form = DashboardUserActionForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Provide a reason of at least 10 characters.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    if _is_privileged_account(user):
        raise PermissionDenied("Administrator password resets use the privileged account process.")
    sent = send_password_reset_email(user)
    _record_email_attempt(
        actor=request.user,
        user=user,
        action="user_password_reset_initiated",
        sent=sent,
        reason=form.cleaned_data["reason"],
    )
    if sent:
        messages.success(request, "Password reset instructions were sent to the user's registered email.")
    elif not user.is_active:
        messages.error(request, "Activate and verify this account before sending a password reset link.")
    else:
        messages.error(request, "The password reset email could not be delivered.")
    return redirect("dashboard:user-detail", user_id=user.pk)


@dashboard_admin_required
@require_POST
def user_activation_resend(request, user_id):
    user = get_object_or_404(_user_queryset(), pk=user_id)
    form = DashboardUserActionForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Provide a reason of at least 10 characters.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    if _is_privileged_account(user):
        raise PermissionDenied("Administrator activation uses the privileged account process.")
    if user.is_active or user.profile.email_verified:
        messages.error(request, "This account is not awaiting email activation.")
        return redirect("dashboard:user-detail", user_id=user.pk)
    try:
        sent = send_activation_email(user)
    except Exception:
        sent = False
    _record_email_attempt(
        actor=request.user,
        user=user,
        action="user_activation_email_attempted",
        sent=sent,
        reason=form.cleaned_data["reason"],
    )
    if sent:
        messages.success(request, "Account activation instructions were sent.")
    else:
        messages.error(request, "The activation email could not be delivered.")
    return redirect("dashboard:user-detail", user_id=user.pk)
