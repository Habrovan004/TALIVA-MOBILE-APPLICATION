import hashlib
import hmac
from collections.abc import Mapping

from django.conf import settings
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle


class LoginAttemptThrottle(AnonRateThrottle):
    scope = "login"


class ActivationResendThrottle(AnonRateThrottle):
    scope = "activation_resend"


class ActivationResendEmailThrottle(SimpleRateThrottle):
    scope = "activation_resend_email"

    def get_cache_key(self, request, view):
        data = request.data
        if not isinstance(data, Mapping):
            return None
        email = data.get("email")
        if not isinstance(email, str) or not email.strip():
            return None
        digest = hmac.new(
            settings.SECRET_KEY.encode(),
            email.strip().lower().encode(),
            hashlib.sha256,
        ).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}
