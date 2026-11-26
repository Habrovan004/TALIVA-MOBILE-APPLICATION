# API Documentation

## API style
The initial backend API will use Django REST Framework and JSON. Function-based endpoints will use `@api_view`.

The full API contract is intentionally deferred until the initial domain models and approved workflows are confirmed.

## Proposed base structure

| Resource area | Intended operations |
|---|---|
| `/api/auth/` | Registration, login, logout, password recovery, and session management |
| `/api/users/` | Authenticated profile and account operations |
| `/api/listings/` | Public discovery and authorized listing management |
| `/api/availability/` | Listing availability operations |
| `/api/bookings/` | Customer booking requests and operator workflows |
| `/api/operators/` | Operator organization and staff operations |
| `/api/admin/` | Platform governance operations |

Exact routes are provisional and require confirmation.

## HTTP conventions
- `200` for successful reads or updates.
- `201` for successful creation.
- `204` for successful deletion or operations without a response body.
- `400` for validation failures.
- `401` for missing or invalid authentication.
- `403` for authenticated users without permission.
- `404` for unavailable resources or hidden objects.
- `409` for confirmed state conflicts.

## Response conventions
Lists should be paginated. Errors should include a machine-readable code and human-readable message without leaking internal details.

Example:

```json
{
  "code": "validation_error",
  "message": "The request contains invalid fields.",
  "fields": {
    "field_name": ["This field is required."]
  }
}
```

## Security requirements
- Apply authentication and object-level authorization to protected endpoints.
- Reject unexpected fields according to the chosen serializer policy.
- Use CORS allowlists for approved web origins.
- Add throttling before public exposure.
- Never return passwords, secrets, provider credentials, or unnecessary personal data.

## Versioning and documentation
The public contract is namespaced as `/api/v1/`. Backward-incompatible changes require a new API version and a documented migration plan. OpenAPI documentation may be added when the domain contracts stabilize.

## Phase 1 API decisions
- API routes must be namespaced under `/api/v1/` before public clients are released.
- Public listing and discovery endpoints may be accessible without authentication.
- Booking creation and customer booking management require authentication.
- Booking confirmation and rejection require operator authorization for the owning organization.
- Operator and administrator endpoints must not use public listing serializers when private fields would be exposed.
- The API must remain provider-neutral because payment integration is deferred.

## Request-and-confirm booking operations

| Operation | Required permission |
|---|---|
| Search public listings | Public |
| Create booking request | Authenticated customer |
| View own booking requests | Booking owner |
| Cancel allowed booking request | Booking owner, subject to policy |
| View organization booking requests | Authorized operator staff |
| Confirm or reject a request | Authorized operator staff |
| Mark fulfillment complete | Authorized operator staff |
| View audit history | Authorized operator or administrator |

The exact request/response fields remain to be finalized during implementation. Status values and transitions must match `DATABASE_DESIGN.md`.

## Implemented authentication endpoints

- `POST /api/v1/auth/register/` — public customer registration.
- `POST /api/v1/auth/login/` — public email/password session login.
- `POST /api/v1/auth/logout/` — authenticated session logout.
- `GET /api/v1/auth/me/` — authenticated current-user identity and role.

Registration creates a customer account. Elevated operator, staff, and administrator roles are not self-assigned.

## Implemented password reset endpoints

- `POST /api/v1/auth/password-reset/` — generic reset request response; sends a signed reset link only for an active matching account.
- `POST /api/v1/auth/password-reset/confirm/` — validates the UID and signed token, validates the new password, and changes the password.

Reset links expire after 3600 seconds by default. Unknown email addresses receive the same response as known active addresses.

## Booking API

Booking and payment status are separate. Only authenticated CUSTOMER accounts can use customer booking routes. See `BOOKING_WORKFLOW.md` for the full request schema, transition rules, expiry configuration and operations command.

Customer routes:

- `GET /api/v1/marketplace/listings/{listing_id}/availability/` — public future availability and remaining capacity for bookable listings.
- `POST /api/v1/bookings/` — creates a pending request and reserves its participant capacity in the same transaction.
- `GET /api/v1/bookings/` — paginated own-booking list.
- `GET /api/v1/bookings/{booking_id}/` — own booking detail.
- `POST /api/v1/bookings/{booking_id}/cancel/` — cancel an eligible own booking.

Cancellation of accepted bookings is permitted through and including 48 hours before the availability's local tour start date and time (`Africa/Dar_es_Salaam`). The backend returns HTTP 409 when fewer than 48 hours remain or the tour has started. Cancellation eligibility is checked inside the transactional transition service, and capacity is released once with the cancellation history entry.

Organization-scoped operator routes:

- `GET /api/v1/operators/organizations/{organization_id}/bookings/`
- `GET /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/`
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/accept/`
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/reject/`
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/complete/`

Operators must be active members of the organization in the URL. Acceptance retains reserved capacity; rejection releases it atomically. The API never accepts client-supplied customer, price, status, payment status, expiry or capacity totals.

When an organization is suspended, active members may still list and view its existing bookings, but all operator writes are denied. Suspension preserves bookings and reservations. Administrators retain booking management authority. Public listing and availability routes omit suspended organizations. Availability start times use Tanzania local time; active organization owners/managers can set or correct a legacy period's time with `PATCH /api/v1/marketplace/organizations/{organization_id}/listings/{listing_id}/availability/{availability_id}/` and `{"start_time":"10:00:00"}`.
