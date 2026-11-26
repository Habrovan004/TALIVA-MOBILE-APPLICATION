# Testing and CI

## Current verification

Backend tests use Django's test runner with an isolated SQLite test database. The application runtime uses PostgreSQL.

Current checks include:

- Django system checks.
- Database migrations.
- Authentication lifecycle and permission tests.
- JWT token tests.
- Operator application, membership, and verification tests.
- Listing status, currency, capacity, and availability tests.
- Public/private marketplace access tests.
- Booking transition and immutable history tests.
- Consistent API validation-error response tests.

## CI plan

GitHub Actions should run on supported pull requests and pushes:

1. Install the declared Python dependencies.
2. Run Ruff linting and formatting checks.
3. Run Django system checks.
4. Run migration consistency checks.
5. Run the full test suite.

CI must use non-production test settings and generated test secrets. Production credentials must never be required.

## Pending quality tooling

Ruff, CI workflow files, centralized API exception formatting, and structured logging are implemented in the backend foundation.

The CI workflow runs without production credentials and uses a generated CI-only Django secret value.
