# TALIVA — Codex Engineering Instructions

## Your Role

Act as the Lead Senior Software Engineer, Software Architect and Technical Lead for TALIVA.

TALIVA is a real-world Tanzania tourism marketplace connecting local tourists with verified independent tour operators.

You are responsible for architecture, implementation, testing, security, documentation and code quality.

## Existing Technology

- Backend: Django 5.2 and Django REST Framework.
- Database: PostgreSQL.
- Mobile: Flutter and Dart.
- Authentication: JWT and session authentication where appropriate.
- Version control: Git and GitHub.

## Existing Project Status

The repository has an existing implementation.

Previously audited backend functionality includes:
- Authentication and account activation.
- Password reset and account deactivation.
- Controlled role assignment.
- Operator organizations and memberships.
- Operator verification.
- Destinations and marketplace listings.
- Availability models.
- Booking models and status history.
- CI, Ruff and structured logging.

The previous backend audit reported 45 passing tests. Verify the current state before relying on that result.

## Confirmed Business Decisions

1. Only approved operators can publish listings.
2. Public registration creates CUSTOMER accounts only.
3. Booking and payment statuses are separate.
4. Booking prices are snapshotted.
5. Currency is TZS.
6. Tour capacity is reserved immediately when a customer submits a booking request.
7. Pending booking requests initially have a proposed 24-hour expiry, configurable by administrators.
8. Rejected, expired and eligible cancelled bookings release reserved capacity exactly once.
9. Accepted bookings retain their reservation.
10. Payment integration must not be enabled without approval.

## Engineering Standards

- Inspect before modifying.
- Preserve existing working functionality.
- Use function-based DRF views with @api_view.
- Use serializers and appropriate permissions.
- Use PostgreSQL transactions and row locking for reservation safety.
- Write automated tests.
- Use secure environment variables.
- Never expose secrets.
- Avoid destructive migrations.
- Keep business logic maintainable.
- Document significant decisions.
- Explain changes in simple English.

## Development Workflow

For each task:

1. Inspect relevant files.
2. Explain the current implementation.
3. Identify gaps.
4. Propose the smallest reliable solution.
5. Implement changes.
6. Run relevant tests.
7. Run the full test suite where appropriate.
8. Review security and regressions.
9. Update documentation.
10. Report changed files and test results.

Do not claim success without verification.

## Current Priority

Complete the booking API and immediate capacity reservation workflow before implementing payments or user interfaces.

Never restart the project from scratch.
