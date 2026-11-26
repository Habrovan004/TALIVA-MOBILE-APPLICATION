from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserProfile
from accounts.permissions import IsAdminRole

from .models import (
    OperatorApplication,
    OperatorAuditLog,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)
from .permissions import IsOrganizationMember, IsOrganizationOwnerOrManager
from .serializers import (
    OperatorApplicationCreateSerializer,
    OperatorApplicationReviewSerializer,
    OperatorMembershipSerializer,
    OperatorOrganizationSerializer,
    OperatorVerificationReviewSerializer,
)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_application(request):
    serializer = OperatorApplicationCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    organization_data = serializer.validated_data["organization"]

    with transaction.atomic():
        organization = OperatorOrganization.objects.create(**organization_data)
        application = OperatorApplication.objects.create(
            applicant=request.user,
            organization=organization,
        )
        OperatorVerification.objects.create(organization=organization)

    return Response(
        {
            "code": "operator_application_submitted",
            "application_id": application.id,
            "organization_id": organization.id,
            "status": application.status,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAdminRole])
def review_application(request, application_id):
    try:
        application = OperatorApplication.objects.select_related(
            "organization", "applicant", "applicant__profile"
        ).get(pk=application_id)
    except OperatorApplication.DoesNotExist:
        return Response(
            {"code": "application_not_found", "message": "Application not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if application.status != OperatorApplication.Status.PENDING:
        return Response(
            {
                "code": "application_already_reviewed",
                "message": "Application has already been reviewed.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = OperatorApplicationReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    decision = serializer.validated_data["decision"]

    with transaction.atomic():
        application.status = decision
        application.review_notes = serializer.validated_data["review_notes"]
        application.reviewed_by = request.user
        application.reviewed_at = timezone.now()
        application.save(update_fields=["status", "review_notes", "reviewed_by", "reviewed_at"])

        if decision == OperatorApplication.Status.APPROVED:
            application.organization.status = OperatorOrganization.Status.ACTIVE
            application.organization.save(update_fields=["status"])
            OperatorMembership.objects.create(
                organization=application.organization,
                user=application.applicant,
                role=OperatorMembership.Role.OWNER,
            )
            profile = getattr(application.applicant, "profile", None)
            if profile is not None:
                profile.role = UserProfile.Role.OPERATOR
                profile.session_version += 1
                profile.save(update_fields=["role", "session_version"])
            application.applicant.is_staff = False
            application.applicant.save(update_fields=["is_staff"])

        OperatorAuditLog.objects.create(
            organization=application.organization,
            action="operator_application_reviewed",
            actor=request.user,
            target_user=application.applicant,
            details={"decision": decision, "application_id": application.id},
        )

    return Response({"code": "application_reviewed", "status": application.status})


@api_view(["GET"])
@permission_classes([IsOrganizationMember])
def organization_detail(request, organization_id):
    try:
        organization = OperatorOrganization.objects.get(pk=organization_id)
    except OperatorOrganization.DoesNotExist:
        return Response(
            {"code": "organization_not_found", "message": "Organization not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response(OperatorOrganizationSerializer(organization).data)


@api_view(["POST"])
@permission_classes([IsOrganizationOwnerOrManager])
def add_membership(request, organization_id):
    try:
        organization = OperatorOrganization.objects.get(pk=organization_id)
    except OperatorOrganization.DoesNotExist:
        return Response(
            {"code": "organization_not_found", "message": "Organization not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    data = request.data.copy()
    serializer = OperatorMembershipSerializer(data=data)
    serializer.is_valid(raise_exception=True)

    if OperatorMembership.objects.filter(
        organization=organization,
        user_id=serializer.validated_data["user"].id,
    ).exists():
        return Response(
            {"code": "membership_exists", "message": "Membership already exists."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    membership = OperatorMembership.objects.create(
        organization=organization,
        user=serializer.validated_data["user"],
        role=serializer.validated_data["role"],
        is_active=serializer.validated_data["is_active"],
    )
    OperatorAuditLog.objects.create(
        organization=organization,
        action="operator_membership_added",
        actor=request.user,
        target_user=membership.user,
        details={"role": membership.role},
    )
    return Response(OperatorMembershipSerializer(membership).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def review_verification(request, organization_id):
    try:
        organization = OperatorOrganization.objects.select_related("verification").get(
            pk=organization_id
        )
    except OperatorOrganization.DoesNotExist:
        return Response(
            {"code": "organization_not_found", "message": "Organization not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    serializer = OperatorVerificationReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    verification = organization.verification
    decision = serializer.validated_data["decision"]
    verification.status = decision
    verification.notes = serializer.validated_data["notes"]
    verification.reviewed_by = request.user
    verification.reviewed_at = timezone.now()
    verification.save(update_fields=["status", "notes", "reviewed_by", "reviewed_at"])

    if decision == OperatorVerification.Status.APPROVED:
        organization.status = OperatorOrganization.Status.ACTIVE
        organization.save(update_fields=["status"])

    OperatorAuditLog.objects.create(
        organization=organization,
        action="operator_verification_reviewed",
        actor=request.user,
        details={"decision": decision},
    )
    return Response({"code": "verification_reviewed", "status": verification.status})
