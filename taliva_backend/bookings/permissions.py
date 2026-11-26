from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.models import UserProfile
from operators.models import OperatorMembership


class IsCustomer(BasePermission):
    message = "Only customer accounts can use customer booking endpoints."

    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return bool(
            request.user
            and request.user.is_authenticated
            and profile
            and profile.role == UserProfile.Role.CUSTOMER
        )


class IsBookingOrganizationMember(BasePermission):
    message = "You must be an active member of this operator organization."

    def has_permission(self, request, view):
        user = request.user
        profile = getattr(user, "profile", None)
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or (profile and profile.role == UserProfile.Role.ADMIN):
            return True
        if not profile:
            return False
        if profile.role == UserProfile.Role.CUSTOMER:
            return False
        organization_id = view.kwargs.get("organization_id")
        membership = (
            OperatorMembership.objects.select_related("organization")
            .filter(
                organization_id=organization_id,
                user=user,
                is_active=True,
            )
            .first()
        )
        if membership is None:
            return False
        if request.method not in SAFE_METHODS and membership.organization.status == "suspended":
            return False
        return True
