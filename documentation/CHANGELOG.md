# Changelog

All notable repository foundation changes should be recorded here.

## [0.8.0] - 2026-11-19

### Added
- Operator organization, application, membership, document, verification, and audit models.
- Administrator application review and verification review workflows.
- Organization-scoped membership access checks.
- Listing categories, destinations, listings, images, and availability models.
- TZS Decimal price validation and positive capacity constraints.
- Public published-listing feed and protected listing/availability management endpoints.

### Verified
- Operator foundation and API tests pass: 31 tests.
- Marketplace model and API tests pass: 9 tests.
- Django system checks and migrations pass.

### Deferred
- Booking implementation and payment gateway integration.
- Listing image upload validation and moderation.
- Search/filtering and pagination improvements.

## [0.9.0] - 2026-11-19

### Added
- Booking, participant, and immutable booking status history models.
- Validated booking transitions: pending, accepted, completed, rejected, and cancelled.
- Separate payment status field with no payment gateway integration.
- Booking capacity, listing relationship, and TZS snapshot validation.

### Verified
- Booking migration and architecture tests pass: 4 tests.

### Deferred
- Customer booking API and notification workflows.
- Transactional availability consumption during booking.

## [1.0.0] - 2026-11-20

### Added
- Ruff lint and format configuration with development requirements.
- GitHub Actions backend CI for linting, formatting, Django checks, migration checks, and tests.
- Centralized DRF exception response formatting.
- Structured console logging configuration for Django and TALIVA loggers.
- API validation-error test coverage.

### Verified
- Ruff checks pass.
- Ruff formatting checks pass.
- Django system checks pass.
- Migration consistency check passes.
- Full backend suite passes: 45 tests.

## [0.7.0] - 2026-11-19

### Added
- Signed email activation and resend endpoints.
- Email verification fields and account activation state.
- Account deactivation and administrator reactivation.
- Session invalidation through session-version middleware.
- Staff/superuser Django admin protection.
- Login attempt throttling at five attempts per minute.
- Immutable role-change audit model and administrator role-change endpoint.
- SimpleJWT mobile access/refresh tokens with refresh rotation and blacklist support.
- Mobile token obtain and logout endpoints.

### Verified
- Django system checks pass.
- Migration checks pass.
- 23 health and account tests pass.

### Deferred
- SMS OTP provider integration.
- Password recovery provider setup beyond console email.
- Operator applications and memberships.
- Listings and availability.

## [0.6.0] - 2026-11-19

### Added
- Signed password reset request and confirmation endpoints.
- Generic password reset responses to reduce account enumeration.
- One-hour configurable reset-token expiration.
- Reset request, unknown-email, valid-confirmation, and invalid-token tests.

### Verified
- Django system check passes.
- 11 health, authentication, and password reset tests pass.

### Remaining Phase B work
- Email verification and account activation.
- Account deactivation and reactivation.
- Login throttling.
- JWT foundation for Flutter.
- Controlled role assignment and role-change audit logging.

## [0.5.0] - 2026-11-19

### Phase A — Environment completed
- PostgreSQL `taliva_dev` is available and owned by `postgres`.
- Django connected successfully with environment-based PostgreSQL configuration.
- All initial Django and accounts migrations applied successfully.
- `.env` remains gitignored and contains no committed credential values.
- Console email backend remains the local default.
- Test database isolation passed through SQLite.

### Verified
- Django system check passes.
- PostgreSQL migrations complete.
- 7 health and account tests pass.

## [0.4.0] - 2026-11-18

### Added
- Django accounts application and `UserProfile` role model.
- Customer, operator, staff, and administrator role choices.
- Session registration, login, logout, and current-user endpoints.
- Basic role-oriented permissions for operator, staff, and administrator areas.
- Authentication endpoint tests.

### Verified
- Database migrations apply successfully.
- Django system check passes.
- Health and authentication test suite passes: 7 tests.

### Security notes
- Registration cannot assign elevated roles.
- Login errors do not distinguish missing accounts.
- Session cookies are HTTP-only; secure-cookie behavior is environment-configurable.

### Deferred
- Phone/SMS OTP authentication.
- Password reset and account recovery.
- Operator onboarding and role-assignment workflows.

## [0.3.0] - 2026-11-18

### Added
- Isolated Python virtual environment for the backend foundation.
- Django 5.2 and DRF backend configuration.
- Environment-file loading for local configuration.
- Versioned public health endpoint at `/api/v1/health/`.
- DRF authentication, permission, pagination, and throttling defaults.
- Automated health endpoint test.

### Verified
- Django system check passes.
- Health endpoint test passes.

### Deferred
- Email/password and phone OTP account implementations.
- Listings, availability, bookings, operator roles, and audit history.

## [0.2.0] - 2026-11-18

### Confirmed
- Northern Tanzania is the initial market focus.
- Request-and-confirm booking is the initial booking model.
- Payment processing and settlement are deferred.
- Guest browsing, email/password, and phone/SMS OTP are in scope for discovery.
- Northern Tanzania pilot coverage includes Arusha, Kilimanjaro, and approved lake-region destinations.
- Tanzanian shilling (TZS) is the launch currency baseline.
- Cancellation should use a platform-standard framework.
- Formal operator verification is deferred for the discovery baseline.

### Added
- Initial customer, booking, operator, and administrator user journeys.
- A decision log separating confirmed choices from unresolved policy decisions.
- Request-and-confirm lifecycle statuses and transition requirements.
- Booking integrity, personal-data minimization, and API authorization requirements.
- `/api/v1/` as the initial API namespace direction.

### Deferred
- Exact destination list and supported languages.
- Cancellation, refund, dispute, and operator response policies.
- Operator onboarding and verification requirements.
- Payment provider and settlement model.
- Identity provider and SMS OTP production setup.

## [0.1.0] - 2026-11-18

### Added
- Initial TALIVA workspace structure.
- Engineering instructions for GitHub Copilot.
- Project overview and initial scope documentation.
- Software requirements and non-functional requirements.
- Proposed system architecture.
- Initial database entity and relationship design.
- Initial API conventions and resource areas.
- Development roadmap and foundation milestones.
- Repository `.gitignore` covering Flutter, Python, Django, environment files, IDE artifacts, and build outputs.
- Placeholder Flutter and Django project locations.

### Deferred
- Application feature implementation.
- Production infrastructure.
- External service configuration.
- Payment processing.
- Operator onboarding, partnership, regulatory, and approval claims.
