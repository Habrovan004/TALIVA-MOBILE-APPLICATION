from rest_framework.permissions import BasePermission

from .models import OperatorMembership


class IsOrganizationMember(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        organization_id = view.kwargs.get("organization_id")
        if organization_id is None:
            return False
        return OperatorMembership.objects.filter(
            organization_id=organization_id,
            user=request.user,
            is_active=True,
        ).exists()


class IsOrganizationOwnerOrManager(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        organization_id = view.kwargs.get("organization_id")
        if organization_id is None:
            return False
        return OperatorMembership.objects.filter(
            organization_id=organization_id,
            user=request.user,
            is_active=True,
            organization__status="active",
            role__in=[
                OperatorMembership.Role.OWNER,
                OperatorMembership.Role.MANAGER,
            ],
        ).exists()
