from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from accounts.models import AccountStatusAuditLog, RoleChangeAuditLog, UserProfile
from accounts.services import set_account_active
from bookings.models import Booking, BookingStatusHistory
from dashboard.models import DashboardAuditLog, UserDeletionAuditLog
from operators.models import (
    OperatorApplication,
    OperatorAuditLog,
    OperatorDocument,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)

from .permissions import is_dashboard_admin


def user_deletion_blockers(user, actor=None):
    """Return concrete retention reasons; no business or audit rows are removed."""
    blockers = []
    profile = getattr(user, "profile", None)
    if actor and user.pk == actor.pk:
        blockers.append("You cannot permanently delete your own administrator account.")
    if user.is_superuser:
        blockers.append("Superuser accounts are protected from dashboard deletion.")
    if profile and profile.role == UserProfile.Role.ADMIN:
        blockers.append("Administrator accounts are managed through the privileged process.")
    checks = (
        (Booking.objects.filter(customer=user), "The user has booking or payment history."),
        (RoleChangeAuditLog.objects.filter(user=user), "The user has immutable role-change history."),
        (RoleChangeAuditLog.objects.filter(changed_by=user), "The user is recorded as an actor in role-change history."),
        (AccountStatusAuditLog.objects.filter(user=user), "The user has immutable account-status history."),
        (AccountStatusAuditLog.objects.filter(changed_by=user), "The user is recorded as an actor in account-status history."),
        (BookingStatusHistory.objects.filter(actor=user), "The user is recorded as an actor in booking history."),
        (OperatorApplication.objects.filter(applicant=user), "The user has operator application or verification history."),
        (OperatorApplication.objects.filter(reviewed_by=user), "The user is recorded as an operator application reviewer."),
        (OperatorMembership.objects.filter(user=user), "The user has operator organization membership history."),
        (OperatorDocument.objects.filter(uploaded_by=user), "The user uploaded operator verification documents."),
        (OperatorDocument.objects.filter(reviewed_by=user), "The user reviewed operator verification documents."),
        (OperatorVerification.objects.filter(reviewed_by=user), "The user is recorded as an operator verification reviewer."),
        (OperatorAuditLog.objects.filter(actor=user), "The user is recorded as an actor in operator audit history."),
        (OperatorAuditLog.objects.filter(target_user=user), "The user is referenced in operator audit history."),
        (DashboardAuditLog.objects.filter(actor=user), "The user is an actor in immutable dashboard audit history."),
        (UserDeletionAuditLog.objects.filter(actor=user), "The user is an actor in permanent-deletion audit history."),
    )
    blockers.extend(message for queryset, message in checks if queryset.exists())
    return list(dict.fromkeys(blockers))


def _revoke_user_sessions(user):
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        try:
            if session.get_decoded().get("_auth_user_id") == str(user.pk):
                session.delete()
        except (ValueError, TypeError):
            # Malformed session payloads cannot authenticate this user.
            continue


@transaction.atomic
def permanently_delete_dashboard_user(*, user_id, actor, reason):
    """Delete only eligible users, while retaining an independent audit snapshot."""
    actor = (
        User.objects.select_for_update(of=("self",))
        .select_related("profile")
        .filter(pk=actor.pk)
        .first()
    )
    if actor is None or not is_dashboard_admin(actor):
        raise PermissionDenied("An active dashboard administrator is required.")
    target = (
        User.objects.select_for_update(of=("self",))
        .select_related("profile")
        .filter(pk=user_id)
        .first()
    )
    if target is None:
        raise ValidationError("User account not found.")
    blockers = user_deletion_blockers(target, actor)
    if blockers:
        raise ValidationError(blockers)
    if not reason or len(reason.strip()) < 10:
        raise ValidationError("A deletion reason of at least 10 characters is required.")

    # Revoke signed refresh credentials before deleting the user. The blacklist
    # app may not be installed in every deployment, so absence is harmless.
    try:
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

        OutstandingToken.objects.filter(user=target).delete()
    except (ImportError, RuntimeError):
        pass
    _revoke_user_sessions(target)

    UserDeletionAuditLog.objects.create(
        deleted_user_id=target.pk,
        deleted_email=target.email,
        deleted_role=(target.profile.role if hasattr(target, "profile") else "superuser"),
        actor=actor,
        actor_email=actor.email,
        reason=reason.strip(),
        details={"username": target.username, "was_active": target.is_active},
    )
    try:
        target.delete()
    except (ProtectedError, IntegrityError) as exc:
        # Any race or additional protected relation rolls back audit creation
        # and session revocation along with the attempted deletion.
        raise ValidationError("A protected business or audit record prevents deletion. Deactivate the account instead.") from exc


@transaction.atomic
def create_dashboard_user(*, actor, data):
    role = data["role"]
    if role not in {
        UserProfile.Role.CUSTOMER,
        UserProfile.Role.OPERATOR,
        UserProfile.Role.STAFF,
    }:
        raise ValidationError("This user role cannot be created from the dashboard.")
    email = data["email"].strip().lower()
    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError("An account with this email already exists.")

    user = User(
        username=email,
        email=email,
        first_name=data.get("first_name", "").strip(),
        last_name=data.get("last_name", "").strip(),
        is_active=False,
        is_staff=role == UserProfile.Role.STAFF,
    )
    user.set_unusable_password()
    user.save()
    # Operator access is granted by the existing application approval service,
    # never by this account-creation form.
    profile_role = UserProfile.Role.CUSTOMER if role == UserProfile.Role.OPERATOR else role
    UserProfile.objects.create(user=user, role=profile_role, email_verified=False)

    organization = None
    if role == UserProfile.Role.OPERATOR:
        organization = OperatorOrganization.objects.create(
            legal_name=data["legal_name"].strip(),
            trading_name=data["trading_name"].strip(),
            email=data["organization_email"].strip().lower(),
            phone=data["phone"].strip(),
            region=data["region"].strip(),
            address=data["address"].strip(),
            status=OperatorOrganization.Status.PENDING,
        )
        OperatorApplication.objects.create(applicant=user, organization=organization)
        OperatorVerification.objects.create(
            organization=organization,
            status=OperatorVerification.Status.PENDING,
        )

    DashboardAuditLog.objects.create(
        actor=actor,
        action="user_created",
        target_type="user",
        target_id=str(user.pk),
        details={
            "role_requested": role,
            "profile_role": profile_role,
            "reason": data["reason"].strip(),
            "operator_organization_id": organization.pk if organization else None,
            "account_active": False,
        },
    )
    return user, organization


@transaction.atomic
def update_dashboard_user(*, user_id, actor, data):
    user = (
        User.objects.select_for_update()
        .select_related("profile")
        .filter(pk=user_id, profile__isnull=False)
        .first()
    )
    if user is None:
        raise ValidationError("User account not found.")
    profile = user.profile
    if user.is_superuser or profile.role == UserProfile.Role.ADMIN:
        raise PermissionDenied("Administrator accounts are managed through the privileged process.")

    old_email = user.email
    old_first_name = user.first_name
    old_last_name = user.last_name
    new_email = data["email"].strip().lower()
    email_changed = old_email.casefold() != new_email.casefold()
    if email_changed:
        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
            raise ValidationError("An account with this email already exists.")
        if User.objects.filter(username__iexact=new_email).exclude(pk=user.pk).exists():
            raise ValidationError("This email is already used as another account's username.")
        user.email = new_email
        user.username = new_email
        profile.email_verified = False
        profile.email_verified_at = None
        if user.is_active:
            user.is_active = False
            AccountStatusAuditLog.objects.create(
                user=user,
                changed_by=actor,
                previous_active=True,
                new_active=False,
                reason=f"Email changed by an administrator: {data['reason'].strip()}"[:500],
            )

    user.first_name = data.get("first_name", "").strip()
    user.last_name = data.get("last_name", "").strip()
    profile.session_version += 1
    user.save(update_fields=["email", "username", "first_name", "last_name", "is_active"])
    profile.save(
        update_fields=["email_verified", "email_verified_at", "session_version"]
    )
    DashboardAuditLog.objects.create(
        actor=actor,
        action="user_profile_updated",
        target_type="user",
        target_id=str(user.pk),
        details={
            "reason": data["reason"].strip(),
            "previous_email": old_email,
            "new_email": user.email,
            "previous_first_name": old_first_name,
            "new_first_name": user.first_name,
            "previous_last_name": old_last_name,
            "new_last_name": user.last_name,
            "email_verification_required": email_changed,
        },
    )
    return user, email_changed


@transaction.atomic
def change_dashboard_user_status(*, user_id, actor, active, reason):
    target = User.objects.select_for_update().select_related("profile").filter(pk=user_id).first()
    if target is None:
        raise ValidationError("User account not found.")
    if target.pk == actor.pk:
        raise PermissionDenied("You cannot change your own account status here.")
    if target.is_superuser or (
        getattr(target, "profile", None) and target.profile.role == UserProfile.Role.ADMIN
    ):
        raise PermissionDenied("Administrator accounts are managed through the privileged process.")
    updated_user = set_account_active(
        user_id=target.pk,
        active=active,
        actor=actor,
        reason=reason,
    )
    DashboardAuditLog.objects.create(
        actor=actor,
        action="user_account_activated" if active else "user_account_deactivated",
        target_type="user",
        target_id=str(target.pk),
        details={"reason": reason.strip(), "email": target.email},
    )
    return updated_user
