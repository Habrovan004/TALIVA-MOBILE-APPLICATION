# Database Design

## Core entities

### User
A platform account with identity, authentication state, profile, status, and assigned roles.

### Role
A named authorization category such as customer, operator staff, support, or administrator. Exact permissions require confirmation.

### Operator
A tour operator organization. This entity represents an organization rather than a personal account.

### OperatorStaff
A link between a user and an operator organization, with organization-specific status and role.

### Listing
A bookable or inquiry-based tourism service offered by an operator. Initial fields may include title, description, status, location, duration, capacity, and pricing information.

### ListingAvailability
An availability period or service instance for a listing. The granularity of availability is still to be confirmed.

### Booking
A customer's request or confirmed reservation. Status, timestamps, parties, and lifecycle events must be auditable.

### BookingParticipant
One or more travelers associated with a booking. Personal fields must remain minimal and policy-driven.

### Payment
A future financial record for a payment, refund, or settlement. Financial-provider integration is not approved at foundation stage.

### Review
A future customer review for a completed experience. Moderation and eligibility rules require confirmation.

### AuditEvent
An append-oriented record of security-sensitive or business-critical actions.

## Proposed relationships
- User to Role: many-to-many.
- User to OperatorStaff: one-to-many.
- Operator to OperatorStaff: one-to-many.
- Operator to Listing: one-to-many.
- Listing to ListingAvailability: one-to-many.
- Customer User to Booking: one-to-many.
- Booking to BookingParticipant: one-to-many.
- Booking to Payment: one-to-many, because future retries/refunds may exist.
- Booking or Listing to Review: review access and uniqueness rules require confirmation.
- Acting User to AuditEvent: optional many-to-one, while preserving events if a user is removed.

## Design rules
- Use database constraints and model validation for invariants.
- Prefer explicit status choices and timestamps for lifecycle records.
- Use migrations for every schema change.
- Store currency separately from numeric amounts and avoid floating-point currency calculations.
- Confirm deletion and retention behavior before modeling personal data.

## Phase 1 booking design decisions

### Booking lifecycle
The initial booking is a request-and-confirm workflow. The database must preserve immutable history for status changes rather than relying only on the current status field.

Recommended state transitions:
- `pending` → `confirmed` by authorized operator staff.
- `pending` → `rejected` by authorized operator staff.
- `pending` or `confirmed` → `cancelled_by_customer` by the customer according to policy.
- `pending` or `confirmed` → `cancelled_by_operator` by authorized operator staff.
- `confirmed` → `completed` after operational fulfillment.

Direct transitions such as `draft` → `confirmed` are not allowed. Terminal states require explicit audit events.

### Booking integrity
- Store participant count and capacity snapshots on the booking if availability or listing capacity changes later.
- Store booking currency and monetary fields only after the payment policy is confirmed.
- Use database constraints or transactions to prevent overbooking.
- Store all status changes in a dedicated booking history entity.
- Do not store OTP codes or password-reset secrets as normal application data.

### Personal data minimization
The initial booking participant data should be limited to fields required for fulfillment. National identity numbers, passport numbers, and sensitive medical information must not be collected unless explicitly approved.
