from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .activation_email import send_activation_email
from .activation_service import ActivationIssue, activate_account
from .models import AccountStatusAuditLog, RoleChangeAuditLog, UserProfile
from .permissions import IsAdminRole
from .serializers import (
    AccountReactivationSerializer,
    ActivationConfirmSerializer,
    ActivationResendSerializer,
    LoginSerializer,
    MobileTokenLogoutSerializer,
    MobileTokenObtainSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PrivilegedAdminPromotionSerializer,
    RegistrationSerializer,
    RoleChangeSerializer,
    SafeTokenRefreshSerializer,
)
from .services import send_password_reset_email, set_account_active
from .throttling import (
    ActivationResendEmailThrottle,
    ActivationResendThrottle,
    LoginAttemptThrottle,
)
from .tokens import check_activation_token, make_activation_token


class SafeTokenRefreshView(TokenRefreshView):
    serializer_class = SafeTokenRefreshSerializer


def user_payload(user):
    profile = getattr(user, "profile", None)
    return {
        "id": user.id,
        "email": user.email,
        "role": profile.role if profile else UserProfile.Role.CUSTOMER,
    }


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                is_active=False,
            )
            UserProfile.objects.create(user=user, role=UserProfile.Role.CUSTOMER)
    except Exception:
        return Response(
            {"code": "account_creation_failed", "message": "Unable to create the account."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        email_sent = send_activation_email(user)
    except Exception:
        # Keep provider details and activation-token material out of API errors
        # and application logs. The inactive account can retry via resend.
        email_sent = False

    if email_sent and settings.EMAIL_BACKEND == "django.core.mail.backends.console.EmailBackend":
        code = "activation_email_console"
        message = (
            "Account created. This development email backend writes to the server terminal "
            "instead of delivering to an inbox."
        )
    elif email_sent:
        code = "activation_required"
        message = "Account created. Check your email to activate the account."
    else:
        code = "activation_delivery_failed"
        message = (
            "Account created, but activation email delivery failed. You can retry from the app."
        )

    return Response(
        {"code": code, "message": message},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginAttemptThrottle])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"].strip().lower()
    password = serializer.validated_data["password"]
    candidate = User.objects.filter(email__iexact=email).first()

    if candidate is not None and not candidate.is_active:
        if candidate.check_password(password):
            return Response(
                {"code": "account_inactive", "message": "Activate your account before signing in."},
                status=status.HTTP_403_FORBIDDEN,
            )

    user = authenticate(request, username=email, password=password)

    if user is None:
        return Response(
            {"code": "invalid_credentials", "message": "Invalid email or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_active:
        return Response(
            {"code": "account_inactive", "message": "This account is inactive."},
            status=status.HTTP_403_FORBIDDEN,
        )

    login(request, user)
    profile = getattr(user, "profile", None)
    if profile is not None:
        request.session["taliva_session_version"] = profile.session_version
    return Response({"user": user_payload(user)}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response({"code": "logged_out", "message": "Logout successful."})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request):
    return Response({"user": user_payload(request.user)})


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_request(request):
    serializer = PasswordResetRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"].strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=True).first()

    if user is not None:
        send_password_reset_email(user)

    return Response(
        {
            "code": "password_reset_requested",
            "message": "If an active account matches that email, password reset instructions were sent.",
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm(request):
    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        uid = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
        user = User.objects.get(pk=uid, is_active=True)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(
        user,
        serializer.validated_data["token"],
    ):
        return Response(
            {
                "code": "invalid_or_expired_reset",
                "message": "The reset link is invalid or has expired.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])

    return Response({"code": "password_reset_complete", "message": "Password reset successful."})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([ActivationResendThrottle, ActivationResendEmailThrottle])
def activation_resend(request):
    serializer = ActivationResendSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"].strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=False).first()

    if user is not None:
        profile = UserProfile.objects.filter(user=user).first()
        if profile is not None and not profile.email_verified:
            try:
                send_activation_email(user)
            except Exception:
                # The same response is returned for eligible and unknown emails.
                pass

    return Response(
        {
            "code": "activation_resend_processed",
            "message": (
                "If an account with this email is awaiting activation and email delivery is "
                "available, activation instructions will be sent."
            ),
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def activation_confirm(request):
    serializer = ActivationConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        activate_account(serializer.validated_data["token"])
    except ActivationIssue as issue:
        if issue.code in {"activation_invalid", "activation_expired"}:
            code = "invalid_or_expired_activation"
            message = "The activation link is invalid or has expired."
            response_status = status.HTTP_400_BAD_REQUEST
        elif issue.code == "activation_already_used":
            code = issue.code
            message = "This activation link has already been used."
            response_status = status.HTTP_409_CONFLICT
        else:
            code = issue.code
            message = "The account cannot be activated."
            response_status = status.HTTP_400_BAD_REQUEST
        return Response(
            {"code": code, "message": message},
            status=response_status,
        )

    return Response({"code": "account_activated", "message": "Account activated successfully."})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def reactivation_request(request):
    serializer = AccountReactivationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"].strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=False).first()

    if user is not None:
        token = make_activation_token(user)
        reactivation_url = f"{settings.ACCOUNT_ACTIVATION_BASE_URL.rstrip('/')}/{token}/"
        send_mail(
            subject="Re-activate your TALIVA account",
            message=f"Use this link to re-activate your account: {reactivation_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )

    return Response(
        {
            "code": "reactivation_email_sent",
            "message": "If an account with that email exists, a reactivation link has been sent.",
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def reactivation_confirm(request):
    serializer = ActivationConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        payload = check_activation_token(
            serializer.validated_data["token"],
            settings.ACCOUNT_ACTIVATION_TIMEOUT,
        )
        if payload.get("action") != "reactivate":
            raise signing.BadSignature("Invalid reactivation action")
        user = User.objects.get(pk=payload["uid"], email__iexact=payload["email"])
    except (KeyError, TypeError, ValueError, User.DoesNotExist, signing.BadSignature):
        user = None

    if user is None:
        return Response(
            {
                "code": "invalid_or_expired_reactivation",
                "message": "The reactivation link is invalid or has expired.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    profile = getattr(user, "profile", None)
    if profile is None:
        return Response(
            {
                "code": "reactivation_profile_missing",
                "message": "The account cannot be re-activated.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        was_active = user.is_active
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile.email_verified = True
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=["email_verified", "email_verified_at"])
        AccountStatusAuditLog.objects.create(
            user=user,
            changed_by=request.user,
            previous_active=was_active,
            new_active=True,
            reason="Account reactivated through the signed reactivation link.",
        )

    return Response(
        {"code": "account_reactivated", "message": "Account re-activated successfully."}
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def deactivate_account(request):
    try:
        set_account_active(
            user_id=request.user.pk,
            active=False,
            actor=request.user,
            reason="Account owner requested deactivation.",
        )
    except DjangoPermissionDenied as exc:
        return Response({"code": "account_status_forbidden", "message": str(exc)}, status=403)
    except DjangoValidationError as exc:
        return Response({"code": "account_status_invalid", "message": exc.messages[0]}, status=400)

    logout(request)
    request.session.flush()

    return Response({"code": "account_deactivated", "message": "Account deactivated successfully."})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def reactivate_account(request):
    serializer = AccountReactivationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        target = User.objects.select_related("profile").get(pk=serializer.validated_data["user_id"])
    except User.DoesNotExist:
        return Response(
            {"code": "account_not_found", "message": "Account not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        set_account_active(
            user_id=target.pk,
            active=True,
            actor=request.user,
            reason="Administrator reactivated the account.",
        )
    except DjangoValidationError as exc:
        message = exc.messages[0]
        code = "email_not_verified" if "email" in message.lower() else "account_status_invalid"
        return Response({"code": code, "message": message}, status=status.HTTP_400_BAD_REQUEST)

    return Response({"code": "account_reactivated", "message": "Account reactivated successfully."})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def change_role(request):
    serializer = RoleChangeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        target = User.objects.select_related("profile").get(pk=serializer.validated_data["user_id"])
    except User.DoesNotExist:
        return Response(
            {"code": "account_not_found", "message": "Account not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    profile = getattr(target, "profile", None)
    if profile is None:
        return Response(
            {"code": "account_profile_missing", "message": "Account profile is missing."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    new_role = serializer.validated_data["new_role"]
    if new_role == UserProfile.Role.ADMIN:
        return Response(
            {
                "code": "use_privileged_admin_promotion",
                "message": "Admin role promotion uses the dedicated superuser process.",
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    if target.is_superuser:
        return Response(
            {"code": "superuser_management_restricted", "message": "Superuser accounts use the privileged account process."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if profile.role == UserProfile.Role.ADMIN and not request.user.is_superuser:
        return Response(
            {"code": "admin_role_privileged", "message": "Only a Django superuser can assign or change an admin role."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if new_role == UserProfile.Role.OPERATOR:
        return Response(
            {
                "code": "operator_application_required",
                "message": "Operator role requires an approved operator application and membership.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if new_role in {UserProfile.Role.STAFF, UserProfile.Role.ADMIN}:
        if not target.is_active or not profile.email_verified:
            return Response(
                {
                    "code": "account_not_eligible",
                    "message": "Staff and admin roles require an active, verified account.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    previous_role = profile.role
    if previous_role == new_role:
        return Response(
            {"code": "role_unchanged", "message": "The account already has that role."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        profile.role = new_role
        profile.session_version += 1
        profile.save(update_fields=["role", "session_version"])

        target.is_staff = new_role in {UserProfile.Role.STAFF, UserProfile.Role.ADMIN}
        target.is_superuser = False
        target.save(update_fields=["is_staff", "is_superuser"])

        RoleChangeAuditLog.objects.create(
            user=target,
            previous_role=previous_role,
            new_role=new_role,
            changed_by=request.user,
            reason=serializer.validated_data["reason"],
        )

    return Response(
        {
            "code": "role_changed",
            "message": "Role changed successfully.",
            "previous_role": previous_role,
            "new_role": new_role,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def promote_admin_role(request):
    if not request.user.is_superuser:
        return Response(
            {"code": "superuser_required", "message": "Only a Django superuser can promote an admin."},
            status=status.HTTP_403_FORBIDDEN,
        )
    serializer = PrivilegedAdminPromotionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        target = User.objects.select_for_update().select_related("profile").get(
            pk=serializer.validated_data["user_id"]
        )
    except User.DoesNotExist:
        return Response(
            {"code": "account_not_found", "message": "Account not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    if target.is_superuser:
        return Response(
            {"code": "superuser_role_unchangeable", "message": "Superuser roles are managed separately."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    profile = UserProfile.objects.select_for_update().filter(user=target).first()
    if profile is None:
        return Response(
            {"code": "account_profile_missing", "message": "Account profile is missing."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not target.is_active or not profile.email_verified:
        return Response(
            {"code": "account_not_eligible", "message": "Admin promotion requires an active, verified account."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if profile.role == UserProfile.Role.ADMIN:
        return Response(
            {"code": "role_unchanged", "message": "This account is already an admin."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    previous_role = profile.role
    with transaction.atomic():
        profile.role = UserProfile.Role.ADMIN
        profile.session_version += 1
        profile.save(update_fields=["role", "session_version"])
        target.is_staff = True
        target.save(update_fields=["is_staff"])
        RoleChangeAuditLog.objects.create(
            user=target,
            previous_role=previous_role,
            new_role=UserProfile.Role.ADMIN,
            changed_by=request.user,
            reason=serializer.validated_data["reason"],
        )
    return Response(
        {"code": "role_changed", "message": "Admin role promoted through the privileged process."},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_token_obtain(request):
    serializer = MobileTokenObtainSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.validated_data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mobile_token_logout(request):
    serializer = MobileTokenLogoutSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        refresh = RefreshToken(serializer.validated_data["refresh"])
        refresh.blacklist()
    except (TokenError, KeyError):
        return Response(
            {"code": "invalid_refresh_token", "message": "Refresh token is invalid."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response({"code": "mobile_logged_out", "message": "Mobile logout successful."})
