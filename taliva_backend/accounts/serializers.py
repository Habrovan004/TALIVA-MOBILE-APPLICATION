from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken


class SafeTokenRefreshSerializer(TokenRefreshSerializer):
    """Reject refresh tokens for deleted accounts as authentication failures."""

    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except User.DoesNotExist as exc:
            raise AuthenticationFailed("The account associated with this token is unavailable.") from exc


class InactiveAccountError(APIException):
    status_code = 403
    default_detail = "Activate your account before signing in."
    default_code = "account_inactive"


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def to_internal_value(self, data):
        if isinstance(data, dict):
            unexpected_fields = sorted(set(data) - set(self.fields))
            if unexpected_fields:
                raise serializers.ValidationError(
                    {
                        "non_field_errors": [
                            "Unexpected fields are not accepted: " + ", ".join(unexpected_fields)
                        ]
                    }
                )
        return super().to_internal_value(data)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        password_validation.validate_password(value)
        return value


class ActivationConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()


class ActivationResendSerializer(serializers.Serializer):
    email = serializers.EmailField()


class AccountReactivationSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)


class RoleChangeSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
    new_role = serializers.ChoiceField(choices=["customer", "operator", "staff", "admin"])
    reason = serializers.CharField(min_length=10, max_length=500, trim_whitespace=True)


class PrivilegedAdminPromotionSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(min_length=10, max_length=500, trim_whitespace=True)


class MobileTokenObtainSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        candidate = User.objects.filter(email__iexact=email).first()

        if candidate is not None and candidate.check_password(password) and not candidate.is_active:
            raise InactiveAccountError()

        user = authenticate(username=email, password=password)
        if user is None or not user.is_active:
            raise serializers.ValidationError(
                {"code": "invalid_credentials", "message": "Invalid email or password."}
            )

        profile = getattr(user, "profile", None)
        refresh = RefreshToken.for_user(user)
        refresh["role"] = profile.role if profile else "customer"
        refresh["email"] = user.email

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class MobileTokenLogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
