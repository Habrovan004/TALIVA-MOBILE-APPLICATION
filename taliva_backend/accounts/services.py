from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.debug import sensitive_variables

from .models import AccountStatusAuditLog, UserProfile


@sensitive_variables("token", "reset_url")
def send_password_reset_email(user):
    """Send the existing signed password-reset flow without exposing its token."""
    if not user.is_active:
        return False
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = f"{settings.PASSWORD_RESET_BASE_URL.rstrip('/')}/{uid}/{token}/"
    sent = send_mail(
        subject="Reset your TALIVA password",
        message=f"Use this link to reset your password: {reset_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )
    return sent == 1


@transaction.atomic
def set_account_active(*, user_id, active, actor, reason=""):
    user = User.objects.select_for_update().filter(pk=user_id).first()
    if user is None:
        raise ValidationError("Account not found.")
    if user.is_superuser or (
        getattr(user, "profile", None)
        and user.profile.role == UserProfile.Role.ADMIN
        and not active
    ):
        raise PermissionDenied("Administrator accounts cannot be deactivated here.")
    profile = UserProfile.objects.select_for_update().filter(user=user).first()
    if active:
        if profile is None or not profile.email_verified:
            raise ValidationError("Verify the account email before activation.")
    if user.is_active == active:
        raise ValidationError("The account already has that status.")

    previous_active = user.is_active
    user.is_active = active
    user.save(update_fields=["is_active"])
    if profile is not None:
        profile.session_version += 1
        profile.save(update_fields=["session_version"])
    AccountStatusAuditLog.objects.create(
        user=user,
        changed_by=actor,
        previous_active=previous_active,
        new_active=active,
        reason=reason[:500],
    )
    return user
