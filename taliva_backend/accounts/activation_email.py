import math
from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

from .tokens import make_activation_token


def build_activation_url(token):
    base_url = settings.TALIVA_PUBLIC_BASE_URL.rstrip("/")
    path = reverse("browser-account-activation")
    return f"{base_url}{path}?{urlencode({'token': token})}"


def send_activation_email(user):
    activation_url = build_activation_url(make_activation_token(user))
    context = {
        "activation_url": activation_url,
        "activation_hours": max(1, math.ceil(settings.ACCOUNT_ACTIVATION_TIMEOUT / 3600)),
    }
    text_body = render_to_string("accounts/emails/activation_email.txt", context)
    html_body = render_to_string("accounts/emails/activation_email.html", context)
    message = EmailMultiAlternatives(
        subject="Activate your TALIVA account",
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")
    return message.send(fail_silently=False) == 1
