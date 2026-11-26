# Operator Onboarding

## Current workflow

1. An authenticated user submits organization details.
2. TALIVA creates a `PENDING` operator application and organization.
3. An administrator reviews and approves or rejects the application.
4. Approval creates an `OWNER` membership and grants the applicant the `OPERATOR` profile role.
5. Verification is reviewed separately by an administrator.
6. Only organizations with approved verification may publish listings.

## Documents and verification

Operator documents are stored as reviewable records with pending, approved, or rejected status. A submitted document does not imply that a license is valid, that an operator is endorsed, or that regulatory approval exists.

## Access controls

- Organization data is visible to active members of that organization.
- Owners and managers can manage organization content.
- Staff members have limited organization access.
- Administrators review applications and verification.
- Operator role assignment is not available through public registration or generic role changes.

## Deferred work

- Document upload API validation and malware scanning.
- Formal business verification policy.
- Membership invitation and removal workflows.
- Operator service-level and response policies.
- Destination-specific onboarding rules.
