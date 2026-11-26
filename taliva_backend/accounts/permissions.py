from rest_framework.permissions import BasePermission

from .models import UserProfile


class IsOperator(BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or (
                    profile
                    and profile.role
                    in {
                        UserProfile.Role.OPERATOR,
                        UserProfile.Role.STAFF,
                        UserProfile.Role.ADMIN,
                    }
                )
            )
        )


class IsStaffRole(BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or (profile and profile.role in {UserProfile.Role.STAFF, UserProfile.Role.ADMIN})
            )
        )


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or (profile and profile.role == UserProfile.Role.ADMIN))
        )
