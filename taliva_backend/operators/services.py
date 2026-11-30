from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import UserProfile

from .models import (
    OperatorApplication,
    OperatorAuditLog,
    OperatorMembership,
    OperatorOrganization,
    OperatorVerification,
)


@transaction.atomic
def review_operator_application(*, application_id, decision, review_notes, actor):
    application = (
        OperatorApplication.objects.select_for_update()
        .select_related("organization", "applicant")
        .filter(pk=application_id)
        .first()
    )
    if application is None:
        raise ValidationError("Operator application not found.")
    if application.status != OperatorApplication.Status.PENDING:
        raise ValidationError("This operator application has already been reviewed.")
    if decision not in {OperatorApplication.Status.APPROVED, OperatorApplication.Status.REJECTED}:
        raise ValidationError("Choose a valid application decision.")
    if decision == OperatorApplication.Status.REJECTED and not review_notes.strip():
        raise ValidationError("Provide a reason when rejecting an application.")

    application.status = decision
    application.review_notes = review_notes.strip()
    application.reviewed_by = actor
    application.reviewed_at = timezone.now()
    application.save(update_fields=["status", "review_notes", "reviewed_by", "reviewed_at"])

    if decision == OperatorApplication.Status.APPROVED:
        organization = application.organization
        organization.status = OperatorOrganization.Status.ACTIVE
        organization.save(update_fields=["status", "updated_at"])
        OperatorMembership.objects.get_or_create(
            organization=organization,
            user=application.applicant,
            defaults={"role": OperatorMembership.Role.OWNER, "is_active": True},
        )
        profile = UserProfile.objects.select_for_update().filter(user=application.applicant).first()
        if profile is not None:
            profile.role = UserProfile.Role.OPERATOR
            profile.session_version += 1
            profile.save(update_fields=["role", "session_version"])
        if application.applicant.is_staff:
            application.applicant.is_staff = False
            application.applicant.save(update_fields=["is_staff"])

    OperatorAuditLog.objects.create(
        organization=application.organization,
        action="operator_application_reviewed",
        actor=actor,
        target_user=application.applicant,
        details={
            "decision": decision,
            "application_id": application.pk,
            "review_notes": application.review_notes,
        },
    )
    return application


@transaction.atomic
def review_operator_verification(*, organization_id, decision, notes, actor):
    organization = (
        OperatorOrganization.objects.select_for_update()
        .filter(pk=organization_id)
        .first()
    )
    if organization is None:
        raise ValidationError("Operator organization not found.")
    verification = (
        OperatorVerification.objects.select_for_update()
        .filter(organization=organization)
        .first()
    )
    if verification is None:
        raise ValidationError("Operator verification record not found.")
    if decision not in OperatorVerification.Status.values:
        raise ValidationError("Choose a valid verification decision.")
    if decision in {OperatorVerification.Status.REJECTED, OperatorVerification.Status.SUSPENDED} and not notes.strip():
        raise ValidationError("Provide a reason for this verification decision.")

    previous_verification_status = verification.status
    previous_organization_status = organization.status
    verification.status = decision
    verification.notes = notes.strip()
    verification.reviewed_by = actor
    verification.reviewed_at = timezone.now()
    verification.save(
        update_fields=["status", "notes", "reviewed_by", "reviewed_at", "updated_at"]
    )
    if decision == OperatorVerification.Status.APPROVED:
        organization.status = OperatorOrganization.Status.ACTIVE
        organization.save(update_fields=["status", "updated_at"])
    elif decision == OperatorVerification.Status.SUSPENDED:
        organization.status = OperatorOrganization.Status.SUSPENDED
        organization.save(update_fields=["status", "updated_at"])

    OperatorAuditLog.objects.create(
        organization=organization,
        action="operator_verification_reviewed",
        actor=actor,
        details={
            "decision": decision,
            "notes": verification.notes,
            "previous_verification_status": previous_verification_status,
            "previous_organization_status": previous_organization_status,
        },
    )
    return verification


@transaction.atomic
def set_organization_suspended(*, organization_id, suspended, reason, actor):
    organization = (
        OperatorOrganization.objects.select_for_update()
        .filter(pk=organization_id)
        .first()
    )
    if organization is None:
        raise ValidationError("Operator organization not found.")
    verification = (
        OperatorVerification.objects.select_for_update()
        .filter(organization=organization)
        .first()
    )
    if verification is None:
        raise ValidationError("Operator verification record not found.")
    if not reason.strip():
        raise ValidationError("A reason is required for this organization status change.")

    if suspended:
        if organization.status != OperatorOrganization.Status.ACTIVE:
            raise ValidationError("Only active organizations can be suspended.")
        previous = {
            "organization_status": organization.status,
            "verification_status": verification.status,
        }
        organization.status = OperatorOrganization.Status.SUSPENDED
        verification.status = OperatorVerification.Status.SUSPENDED
        verification.notes = reason.strip()
        verification.reviewed_by = actor
        verification.reviewed_at = timezone.now()
        verification.save(
            update_fields=["status", "notes", "reviewed_by", "reviewed_at", "updated_at"]
        )
        organization.save(update_fields=["status", "updated_at"])
        action = "organization_suspended"
        details = {**previous, "reason": reason.strip()}
    else:
        if organization.status != OperatorOrganization.Status.SUSPENDED:
            raise ValidationError("This organization is not suspended.")
        suspension = (
            OperatorAuditLog.objects.filter(organization=organization)
            .filter(
                Q(action="organization_suspended")
                | Q(
                    action="operator_verification_reviewed",
                    details__decision=OperatorVerification.Status.SUSPENDED,
                )
            )
            .order_by("-created_at")
            .first()
        )
        if suspension is None:
            raise ValidationError("Suspension history is unavailable; review the organization first.")
        if suspension.action == "operator_verification_reviewed" and suspension.details.get("decision") != OperatorVerification.Status.SUSPENDED:
            raise ValidationError("Suspension history is unavailable; review the organization first.")
        previous_verification = suspension.details.get(
            "verification_status", suspension.details.get("previous_verification_status")
        )
        previous_organization = suspension.details.get(
            "organization_status", suspension.details.get("previous_organization_status")
        )
        if previous_organization != OperatorOrganization.Status.ACTIVE:
            raise ValidationError("Only previously active organizations can be reactivated.")
        if previous_verification not in {
            OperatorVerification.Status.APPROVED,
            OperatorVerification.Status.PENDING,
            OperatorVerification.Status.REJECTED,
        }:
            raise ValidationError("The organization's previous verification state is unavailable.")
        organization.status = OperatorOrganization.Status.ACTIVE
        verification.status = previous_verification
        verification.notes = reason.strip()
        verification.reviewed_by = actor
        verification.reviewed_at = timezone.now()
        verification.save(
            update_fields=["status", "notes", "reviewed_by", "reviewed_at", "updated_at"]
        )
        organization.save(update_fields=["status", "updated_at"])
        action = "organization_reactivated"
        details = {"reason": reason.strip(), "restored_verification_status": previous_verification}

    OperatorAuditLog.objects.create(
        organization=organization,
        action=action,
        actor=actor,
        details=details,
    )
    return organization
