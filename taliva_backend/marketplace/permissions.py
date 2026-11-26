from rest_framework.permissions import BasePermission

from operators.models import OperatorMembership, OperatorVerification


class IsOrganizationContentManager(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        organization_id = view.kwargs.get("organization_id")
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


class IsVerifiedOrganization(BasePermission):
    def has_permission(self, request, view):
        organization_id = view.kwargs.get("organization_id")
        return OperatorVerification.objects.filter(
            organization_id=organization_id,
            status=OperatorVerification.Status.APPROVED,
        ).exists()
