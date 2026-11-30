from django.conf import settings
from django.contrib.auth.models import User
from django.core import signing
from django.db import transaction
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from .models import AccountStatusAuditLog, UserProfile
from .tokens import check_activation_token


class ActivationIssue(Exception):
    MESSAGES = {
        "activation_invalid": (
            "This activation link is invalid. Request a new activation email and try again."
        ),
        "activation_expired": (
            "This activation link has expired. Request a new activation email and try again."
        ),
        "activation_already_used": "This account is already activated. You can sign in.",
        "activation_profile_missing": "We could not activate this account. Contact TALIVA support.",
    }

    def __init__(self, code):
        self.code = code
        super().__init__(self.MESSAGES[code])

    @property
    def message(self):
        return self.MESSAGES[self.code]


@sensitive_variables("token", "payload")
def _pending_activation_subject(token, *, lock=False):
    if not isinstance(token, str) or not token:
        raise ActivationIssue("activation_invalid")

    try:
        payload = check_activation_token(token, settings.ACCOUNT_ACTIVATION_TIMEOUT)
    except signing.SignatureExpired as error:
        raise ActivationIssue("activation_expired") from error
    except signing.BadSignature as error:
        raise ActivationIssue("activation_invalid") from error

    if not isinstance(payload, dict) or payload.get("action") != "activate":
        raise ActivationIssue("activation_invalid")
    user_id = payload.get("uid")
    email = payload.get("email")
    if not isinstance(user_id, str) or not isinstance(email, str):
        raise ActivationIssue("activation_invalid")

    users = User.objects
    if lock:
        users = users.select_for_update()
    try:
        user = users.get(pk=user_id, email__iexact=email)
    except (User.DoesNotExist, TypeError, ValueError):
        raise ActivationIssue("activation_invalid") from None

    profile = UserProfile.objects.filter(user=user).first()
    if profile is None:
        raise ActivationIssue("activation_profile_missing") from None

    if user.is_active or profile.email_verified:
        raise ActivationIssue("activation_already_used")
    return user, profile


@sensitive_variables("token")
def inspect_activation_token(token):
    """Validate the link and return its pending account without changing it."""
    user, _profile = _pending_activation_subject(token)
    return user


@sensitive_variables("token")
def activate_account(token):
    """Activate a pending account under a row lock using the signed token."""
    with transaction.atomic():
        user, profile = _pending_activation_subject(token, lock=True)
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile.email_verified = True
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=["email_verified", "email_verified_at"])
        AccountStatusAuditLog.objects.create(
            user=user,
            changed_by=user,
            previous_active=False,
            new_active=True,
            reason="Account activated through the signed email verification link.",
        )
    return user
