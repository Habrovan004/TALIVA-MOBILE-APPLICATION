# Listings and Availability

## Scope

Phase D establishes marketplace listing and availability foundations. Customer booking is not implemented in this phase.

## Listing entities

- `ListingCategory` — controlled classification such as safari or cultural experience.
- `ListingDestination` — configured destination, region, and country.
- `Listing` — an operator-owned tourism offering.
- `ListingImage` — ordered media with alternative text.
- `ListingAvailability` — date period, local tour start time, configured total capacity and remaining capacity.

## Listing rules

- Listings belong to an operator organization.
- Listing writes require an active owner or manager membership.
- Public listing reads return only `PUBLISHED` listings.
- Publishing requires `OperatorVerification.status=APPROVED`.
- Statuses are `DRAFT`, `PUBLISHED`, `PAUSED`, and `ARCHIVED`.
- Price uses a Decimal field and the initial currency is TZS.
- Price and capacity must be positive.
- Destinations are explicit relations rather than free-text-only values.

## Availability rules

- Availability belongs to one listing.
- End date cannot precede start date.
- Remaining capacity cannot be negative or exceed that period's total; the period total cannot exceed listing capacity.
- New availability periods require a tour start time. Legacy periods can be updated by an active organization owner/manager; public output exposes remaining capacity and start time, but not the configured total.
- Suspended organizations' listings and public availability are hidden. Existing availability and reservations remain intact.
- Duplicate listing/date periods are prevented by a database constraint.
- Booking capacity consumption is deferred until the booking phase.

## API baseline

- `GET /api/v1/marketplace/listings/` — public published listing feed.
- `POST /api/v1/marketplace/organizations/{id}/listings/` — owner/manager listing creation.
- `PATCH /api/v1/marketplace/organizations/{id}/listings/{listing_id}/` — owner/manager update.
- `GET /api/v1/marketplace/organizations/{id}/listings/{listing_id}/availability/` — organization member read.
- `POST /api/v1/marketplace/organizations/{id}/listings/{listing_id}/availability/create/` — owner/manager creation.
- `PATCH /api/v1/marketplace/organizations/{id}/listings/{listing_id}/availability/{availability_id}/` — owner/manager updates the local start time.

## Remaining limitations

- Image upload API and file validation are not implemented.
- Listing search, filtering, pagination, and moderation queues are not implemented.
- Availability overlap rules beyond exact duplicate periods require product confirmation.
- Booking and payment status remain separate future concerns.
