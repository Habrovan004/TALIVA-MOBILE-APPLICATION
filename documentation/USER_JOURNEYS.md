# TALIVA Initial User Journeys

## 1. Public visitor discovery
1. Visitor opens the mobile application or public web experience.
2. Visitor searches or filters public tourism listings.
3. Visitor reviews listing information and public operator details.
4. Visitor starts a booking request.
5. If unauthenticated, the visitor may authenticate with email/password or supported phone OTP.

## 2. Customer booking request
1. Authenticated customer selects a listing and requested availability.
2. Customer enters participant count and required fulfillment details.
3. TALIVA validates availability, required fields, and authorization.
4. TALIVA creates a `pending` booking.
5. Customer receives confirmation that the request is awaiting operator review.

## 3. Operator response
1. Authorized operator staff views the organization’s pending requests.
2. Operator verifies availability and operational feasibility.
3. Operator confirms or rejects the request.
4. TALIVA records the actor, timestamp, reason if supplied, and status transition.
5. Customer sees the updated booking status.

## 4. Customer cancellation
1. Customer opens an eligible own booking.
2. TALIVA checks cancellation policy and current state.
3. Customer submits cancellation with an optional reason.
4. TALIVA records `cancelled_by_customer` and notifies only authorized affected parties.

## 5. Fulfillment completion
1. An operator marks a confirmed booking as complete after the service occurs.
2. TALIVA records the transition and audit event.
3. Future review behavior is not included until review policies are approved.

## 6. Administrative review
1. An authorized administrator searches operational records only for an approved support purpose.
2. Sensitive fields are redacted according to access policy.
3. Administrative actions create immutable audit events.
