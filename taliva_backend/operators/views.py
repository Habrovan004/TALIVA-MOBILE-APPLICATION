from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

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
from .services import review_operator_application, review_operator_verification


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
    serializer = OperatorApplicationReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        application = review_operator_application(
            application_id=application_id,
            decision=serializer.validated_data["decision"],
            review_notes=serializer.validated_data["review_notes"],
            actor=request.user,
        )
    except DjangoValidationError as exc:
        if not OperatorApplication.objects.filter(pk=application_id).exists():
            return Response(
                {"code": "application_not_found", "message": "Application not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"code": "application_review_invalid", "message": exc.messages[0]},
            status=status.HTTP_400_BAD_REQUEST,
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
    serializer = OperatorVerificationReviewSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        verification = review_operator_verification(
            organization_id=organization_id,
            decision=serializer.validated_data["decision"],
            notes=serializer.validated_data["notes"],
            actor=request.user,
        )
    except DjangoValidationError as exc:
        if not OperatorOrganization.objects.filter(pk=organization_id).exists():
            return Response(
                {"code": "organization_not_found", "message": "Organization not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"code": "verification_review_invalid", "message": exc.messages[0]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response({"code": "verification_reviewed", "status": verification.status})
