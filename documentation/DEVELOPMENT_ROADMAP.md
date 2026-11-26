# Development Roadmap

## Phase 0 — Foundation
- Confirm business scope and initial user journeys.
- Confirm customer, operator, and administrative roles.
- Establish repository structure and engineering conventions.
- Create placeholder application projects without feature implementation.

## Phase 1 — Discovery and requirements status
**Status:** Approved for discovery documentation.

Confirmed scope:
- Northern Tanzania initial market.
- Request-and-confirm booking model.
- Deferred payment integration.
- Guest public browsing.
- Email/password and phone/SMS OTP account access.

Exit criteria:
- Product owner confirms open policy decisions.
- Exact supported Northern Tanzania destinations are defined.
- Platform-standard cancellation deadlines and dispute policy are documented.
- TZS display and formatting requirements are approved.
- Customer and operator onboarding fields are minimized and approved.
- API and database contracts are reviewed for authorization boundaries.

## Phase 2 — Backend foundation status
**Status:** Authentication foundation verified.

Completed:
- Isolated Python environment.
- Django and Django REST Framework configuration.
- Environment-based secrets and host configuration.
- Public `/api/v1/health/` endpoint.
- DRF authentication, permission, pagination, and throttling defaults.
- Automated health endpoint test.

Completed in Phase 2:
- Email activation and password reset.
- Account deactivation/reactivation.
- Login throttling and JWT mobile authentication.
- Controlled role changes and immutable audit records.

## Phase 3 — Operator organization and marketplace foundation
**Status:** Verified complete for current foundation scope.

- Operator applications, memberships, and verification workflows.
- Listing categories, destinations, listings, and availability.
- Organization-scoped authorization and published-listing safeguards.

Remaining:
- Document upload validation and moderation.
- Listing search/filtering.
- Transactional availability consumption during booking.

## Phase 4 — Booking architecture status
**Status:** Booking API and immediate capacity reservation implemented; Phase 4.1 cancellation and suspension hardening implemented. Current-environment verification is blocked by the missing declared JWT dependency.

- Customer booking creation, listing, detail and cancellation endpoints implemented.
- Organization-scoped operator booking list, detail, accept, reject and complete endpoints implemented.
- Capacity is reserved on request submission and released on rejection, expiry and eligible cancellation.
- Pending request expiry defaults to 24 hours and is configurable through `BOOKING_PENDING_EXPIRY_HOURS`.
- Expiry processing is available through `manage.py expire_bookings`.
- PostgreSQL row locking protects concurrent reservations; SQLite test results do not verify row-locking behavior.
- Accepted bookings may be cancelled through the instant 48 hours before tour start in `Africa/Dar_es_Salaam`; tour start time is required for new availability periods.
- Suspended organizations retain existing reservations and member read access to bookings; operator writes are blocked while administrators retain management access.
- Listing capacity cannot be reduced below an availability period's configured total; status history is append-only (PostgreSQL trigger plus application guards).
- Payment status remains separate and no payment gateway is integrated.

## Phase 5 — Customer mobile application
- Establish navigation and design foundations.
- Implement public discovery and account flows.
- Integrate approved backend capabilities.
- Add mobile testing and offline/network handling.

## Phase 6 — Operator dashboard
- Implement operator authentication and organization management.
- Add listings, availability, and booking workflows.
- Provide clear operational statuses and audit visibility.

## Phase 7 — Admin dashboard
- Implement least-privilege administration.
- Add account, operator, support, moderation, and audit views.
- Define and test administrative recovery procedures.

## Phase 8 — Quality, security, and launch preparation
- Complete security threat review and privacy assessment.
- Add test coverage and CI checks.
- Conduct performance, accessibility, and backup/recovery testing.
- Confirm operational support and incident procedures.
- Approve production infrastructure only after explicit authorization.

## Phase A — Environment configuration status
**Status:** Verified complete.

- PostgreSQL `taliva_dev` connected successfully.
- Initial migrations applied successfully.
- Django environment and console email configuration verified.
- Existing health and account tests pass.

## Phase B — Authentication and controlled role security
**Status:** Ready for implementation.

Next approved work:
- Email verification and account activation.
- Password reset through email.
- Account deactivation and reactivation controls.
- Login attempt throttling.
- JWT foundation for Flutter.
- Controlled role assignment and role-change audit logging.

## Milestone governance
- Major scope, architecture, dependency, provider, or security decisions require user approval.
- Features must not be implemented outside an approved phase.
- No operator partnership, payment arrangement, or regulatory approval is assumed by this roadmap.
