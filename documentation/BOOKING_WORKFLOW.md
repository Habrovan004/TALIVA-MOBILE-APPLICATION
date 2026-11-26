# Booking Workflow

## Booking and reservation rules

Customer booking requests are pending operator confirmation. Capacity is reserved immediately when a request is created. `ListingAvailability.total_capacity` stores the configured limit for a period; `available_capacity` stores the remaining slots. A database constraint keeps remaining capacity between zero and the period total.

Booking creation locks the availability row with `select_for_update()` inside a PostgreSQL transaction, validates publication, approved operator verification, dates and capacity, creates the pending booking and participants, decreases remaining capacity and records the initial history entry. A failure rolls back the whole transaction. Listing prices and TZS currency are copied to the booking as an immutable price snapshot.

## State transitions

| Event | Transition | Reservation |
|---|---|---|
| Customer submits request | New → `PENDING` | Reserved immediately |
| Operator accepts | `PENDING` → `ACCEPTED` | Retained |
| Operator rejects | `PENDING` → `REJECTED` | Released |
| Pending request expires | `PENDING` → `EXPIRED` | Released |
| Customer cancels | `PENDING` or eligible `ACCEPTED` → `CANCELLED` | Released |
| Operator marks complete | `ACCEPTED` → `COMPLETED` | Retained as historical booking |

Terminal states cannot transition again. If a pending request is past its expiry when an accept, reject or cancellation operation reaches the locked booking, it is changed to `EXPIRED`, capacity is released, and the requested operation returns a conflict. Expiry and rejection/cancellation use the same locked transition path; only a transition from a reserved state can release slots. Repeated requests therefore cannot release capacity twice.

Operator cancellation is not exposed because no separate operator cancellation policy has been approved. Customers may cancel pending bookings before the tour starts. Accepted bookings may be cancelled through and including 48 hours before the tour starts. The cutoff compares the current instant with the availability's actual `start_date` and `start_time` in `Africa/Dar_es_Salaam`; cancellation is rejected after the cutoff or once the tour has started, with HTTP 409. The server controls this policy. A legacy availability record without a start time cannot be cancelled until an authorized organization member sets its time.

Suspending an operator organization does not cancel bookings or release reservations. Existing active members retain read-only access to organization bookings and details. They cannot accept, reject, complete or otherwise write operator data while suspended. Platform administrators retain booking management authority. Public listing and availability responses exclude suspended organizations.

## Expiry configuration and processing

`BOOKING_PENDING_EXPIRY_HOURS` configures how long requests stay pending. It defaults to 24 hours and is read from the environment into Django settings. New requests store a concrete `expires_at` timestamp. Existing pending bookings are backfilled to 24 hours from their creation time by the migration.

Run expiry processing with:

```powershell
cd taliva_backend
.\.venv\Scripts\python.exe manage.py expire_bookings
```

The command processes up to 500 expired requests per run; use `--limit N` to change the batch size. Schedule it periodically using the deployment platform's cron or Windows Task Scheduler. No Celery or Redis service is required.

## API endpoints

Customer endpoints require an authenticated account with the `customer` profile role:

- `GET /api/v1/marketplace/listings/{listing_id}/availability/` — public remaining capacity for future periods of a published listing with an approved operator.
- `PATCH /api/v1/marketplace/organizations/{organization_id}/listings/{listing_id}/availability/{availability_id}/` — set a legacy availability period's start time (`{"start_time":"10:00:00"}`); active owners/managers only.
- `POST /api/v1/bookings/` — submit a request with `listing_id`, `availability_id`, `participant_count`, and one participant name record per participant. The server sets customer, status, price, currency, expiry and reservation values.
- `GET /api/v1/bookings/` — paginated list of the authenticated customer's bookings.
- `GET /api/v1/bookings/{booking_id}/` — view an owned booking.
- `POST /api/v1/bookings/{booking_id}/cancel/` — cancel an eligible owned booking; optional body: `{"reason": "..."}`.

Booking responses include `availability_start_date`, `availability_start_time`, and the end date so customers can see the tour's local scheduled start.

Active members of the relevant operator organization may use:

- `GET /api/v1/operators/organizations/{organization_id}/bookings/` — paginated organization booking list.
- `GET /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/` — view a booking in that organization.
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/accept/` — accept a pending request.
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/reject/` — reject and release a pending request.
- `POST /api/v1/operators/organizations/{organization_id}/bookings/{booking_id}/complete/` — complete an accepted booking.

Transition endpoints accept an optional `reason`. Invalid state transitions and expired requests return HTTP 409. Missing or cross-organization records return 404; users without organization membership receive 403.

## Concurrency and database requirements

PostgreSQL row locks serialize requests for one availability period. All code paths that reserve or release capacity must lock that availability row before locking/updating the booking and must commit status, history and capacity changes in one transaction. SQLite does not implement PostgreSQL row-locking semantics and is used for the default unit/API test database; it cannot establish concurrency safety.

For PostgreSQL integration and concurrency tests, change to `taliva_backend` and run `$env:TALIVA_TEST_POSTGRESQL="true"; ..\.venv\Scripts\python.exe manage.py test bookings.tests.test_api.BookingPostgresConcurrencyTests`. The database role must be able to create and drop the test database. Never use a production database for tests. The timezone-aware cutoff tests also run against the configured `Africa/Dar_es_Salaam` timezone.
