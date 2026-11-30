import os
import sys
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

from config.email_settings import email_settings_from_environment

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY must be set in the environment.")

DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() in {"1", "true", "yes"}
TRUST_X_FORWARDED_PROTO = os.environ.get("DJANGO_TRUST_X_FORWARDED_PROTO", "false").lower() in {
    "1",
    "true",
    "yes",
}
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if TRUST_X_FORWARDED_PROTO else None


def parse_comma_separated_hosts(value):
    return [host.strip() for host in value.split(",") if host.strip()]


ALLOWED_HOSTS = parse_comma_separated_hosts(
    os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
)

TALIVA_PUBLIC_BASE_URL = (
    os.environ.get("TALIVA_PUBLIC_BASE_URL", "http://localhost:8000").strip().rstrip("/")
)
_public_base_parts = urlsplit(TALIVA_PUBLIC_BASE_URL)
if (
    _public_base_parts.scheme not in {"http", "https"}
    or not _public_base_parts.netloc
    or _public_base_parts.query
    or _public_base_parts.fragment
):
    raise RuntimeError("TALIVA_PUBLIC_BASE_URL must be an HTTP or HTTPS origin/base path.")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "accounts.apps.AccountsConfig",
    "dashboard.apps.DashboardConfig",
    "operators.apps.OperatorsConfig",
    "marketplace.apps.MarketplaceConfig",
    "bookings.apps.BookingsConfig",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.middleware.SessionVersionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "dashboard.context_processors.dashboard_notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

RUNNING_TESTS = "test" in sys.argv
USE_SQLITE_TEST_DATABASE = RUNNING_TESTS and os.environ.get(
    "TALIVA_TEST_POSTGRESQL", "false"
).lower() not in {"1", "true", "yes"}

if USE_SQLITE_TEST_DATABASE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "test.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "taliva_dev"),
            "USER": os.environ.get("POSTGRES_USER", "postgres"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": int(os.environ.get("DJANGO_DB_CONN_MAX_AGE", "60")),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Dar_es_Salaam"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "config.exceptions.api_exception_handler",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "login": "5/minute",
        "activation_resend": os.environ.get("ACTIVATION_RESEND_RATE", "5/hour"),
        "activation_resend_email": os.environ.get("ACTIVATION_RESEND_EMAIL_RATE", "3/hour"),
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "structured": {
            "format": "{levelname} {asctime} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "structured",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "taliva": {
            "handlers": ["console"],
            "level": os.environ.get("TALIVA_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
    },
}

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = os.environ.get("DJANGO_SESSION_COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SECURE = os.environ.get("DJANGO_SESSION_COOKIE_SECURE", "false").lower() in {
    "1",
    "true",
    "yes",
}
SESSION_COOKIE_AGE = int(os.environ.get("DJANGO_SESSION_COOKIE_AGE", "28800"))
SESSION_SAVE_EVERY_REQUEST = True

CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = os.environ.get("DJANGO_CSRF_COOKIE_SAMESITE", "Lax")
CSRF_COOKIE_SECURE = os.environ.get("DJANGO_CSRF_COOKIE_SECURE", "false").lower() in {
    "1",
    "true",
    "yes",
}

_email_settings = email_settings_from_environment()
EMAIL_BACKEND = _email_settings["EMAIL_BACKEND"]
EMAIL_HOST = _email_settings["EMAIL_HOST"]
EMAIL_PORT = _email_settings["EMAIL_PORT"]
EMAIL_USE_TLS = _email_settings["EMAIL_USE_TLS"]
EMAIL_USE_SSL = _email_settings["EMAIL_USE_SSL"]
EMAIL_HOST_USER = _email_settings["EMAIL_HOST_USER"]
EMAIL_HOST_PASSWORD = _email_settings["EMAIL_HOST_PASSWORD"]
DEFAULT_FROM_EMAIL = _email_settings["DEFAULT_FROM_EMAIL"]

PASSWORD_RESET_TIMEOUT = int(os.environ.get("DJANGO_PASSWORD_RESET_TIMEOUT", "3600"))
PASSWORD_RESET_BASE_URL = os.environ.get(
    "PASSWORD_RESET_BASE_URL", "http://localhost:3000/reset-password"
)

ACCOUNT_ACTIVATION_TIMEOUT = int(os.environ.get("DJANGO_ACCOUNT_ACTIVATION_TIMEOUT", "86400"))
ACCOUNT_ACTIVATION_BASE_URL = os.environ.get(
    "ACCOUNT_ACTIVATION_BASE_URL", "taliva:///activate?token={token}"
)

BOOKING_PENDING_EXPIRY_HOURS = int(os.environ.get("BOOKING_PENDING_EXPIRY_HOURS", "24"))

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "15"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", "30"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
}
