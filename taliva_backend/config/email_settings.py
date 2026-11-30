import os

SMTP_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
CONSOLE_BACKEND = "django.core.mail.backends.console.EmailBackend"


def email_settings_from_environment(environ=None):
    """Build Django's email settings, preferring authenticated SMTP when configured."""
    environ = os.environ if environ is None else environ
    username = environ.get("EMAIL_HOST_USER", "").strip()
    password = environ.get("EMAIL_HOST_PASSWORD", "")
    smtp_credentials_configured = bool(username and password)

    configured_backend = environ.get("EMAIL_BACKEND", "").strip()
    if smtp_credentials_configured and configured_backend in {"", CONSOLE_BACKEND}:
        backend = SMTP_BACKEND
    else:
        backend = configured_backend or CONSOLE_BACKEND

    default_host = "smtp.gmail.com" if smtp_credentials_configured else "localhost"
    default_port = "587" if smtp_credentials_configured else "25"
    default_tls = "true" if smtp_credentials_configured else "false"

    port_value = environ.get("EMAIL_PORT", default_port).strip()
    try:
        port = int(port_value)
    except ValueError as error:
        raise ValueError("EMAIL_PORT must be an integer.") from error
    if port < 1 or port > 65535:
        raise ValueError("EMAIL_PORT must be between 1 and 65535.")

    use_tls = _parse_bool(environ.get("EMAIL_USE_TLS", default_tls), "EMAIL_USE_TLS")
    use_ssl = _parse_bool(environ.get("EMAIL_USE_SSL", "false"), "EMAIL_USE_SSL")
    if use_tls and use_ssl:
        raise ValueError("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be enabled.")

    from_email = (
        environ.get("DEFAULT_FROM_EMAIL", "").strip() or username or "no-reply@taliva.local"
    )

    return {
        "EMAIL_BACKEND": backend,
        "EMAIL_HOST": environ.get("EMAIL_HOST", default_host).strip() or default_host,
        "EMAIL_PORT": port,
        "EMAIL_USE_TLS": use_tls,
        "EMAIL_USE_SSL": use_ssl,
        "EMAIL_HOST_USER": username,
        "EMAIL_HOST_PASSWORD": password,
        "DEFAULT_FROM_EMAIL": from_email,
    }


def _parse_bool(value, name):
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off", ""}:
        return False
    raise ValueError(f"{name} must be a boolean value.")
