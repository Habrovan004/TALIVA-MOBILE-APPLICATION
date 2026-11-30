import math

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from .activation_service import ActivationIssue, activate_account, inspect_activation_token


@require_http_methods(["GET", "POST"])
@never_cache
@sensitive_post_parameters("token")
@sensitive_variables("request", "token")
def browser_activation(request):
    if request.method == "GET":
        query = request.GET
        token = query.get("token", "")
        if "token" in query:
            # Keep the signed credential available through cached request.GET,
            # but omit it from Django request-path representations in logs.
            request.META["QUERY_STRING"] = ""
    else:
        token = request.POST.get("token", "")
    token_for_form = ""

    if request.method == "GET":
        try:
            inspect_activation_token(token)
            state = "confirmation"
            token_for_form = token
        except ActivationIssue as issue:
            state = issue.code
    else:
        try:
            activate_account(token)
            state = "success"
        except ActivationIssue as issue:
            state = issue.code

    response = render(
        request,
        "accounts/activation_confirmation.html",
        {
            "state": state,
            "token": token_for_form,
            "activation_hours": max(1, math.ceil(settings.ACCOUNT_ACTIVATION_TIMEOUT / 3600)),
        },
    )
    response["Cache-Control"] = "no-store, max-age=0"
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
