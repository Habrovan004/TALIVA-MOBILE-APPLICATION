# Software Requirements

## Functional requirements

### Customer/mobile experience
- Users may view public tourism listings and operator information.
- Users may search and filter listings by supported criteria.
- Authenticated users may create, view, and manage their own booking requests or reservations.
- Users may manage their profile and consent preferences.
- The system should present clear booking status and relevant trip information.

### Operator dashboard
- Authorized operators may manage organization profile and supported services.
- Operators may manage availability and booking records.
- Operators may review customer requests and update approved operational statuses.
- Operator actions should be attributable and auditable.

### Admin dashboard
- Administrators may manage authorized roles and account access.
- Administrators may review operational records and moderation queues.
- The system should provide audit logs for security-sensitive actions.

### Platform/API
- The API must validate inputs and enforce object-level authorization.
- Public, customer, operator, and administrative capabilities must be separated.
- API responses must use consistent JSON structures and HTTP status codes.

## Non-functional requirements

### Security and privacy
- Use authentication, authorization, secure password storage, and HTTPS in deployed environments.
- Apply least-privilege access and role-based permissions.
- Encrypt sensitive data according to approved requirements.
- Log security and business-critical events without storing secrets or unnecessary personal data.
- Support account recovery and secure session lifecycle management.
- Establish retention and deletion processes only after policy decisions are confirmed.

### Reliability
- Services should return clear errors and avoid corrupt partial state.
- Database changes must use migrations and transactional patterns where appropriate.
- Critical workflows should have automated test coverage.

### Performance
- Establish response-time targets during load testing rather than assuming production targets.
- Use pagination for list endpoints and avoid unbounded queries.
- Optimize only after observing measured bottlenecks.

### Maintainability
- Keep configuration separate from code.
- Document public APIs and important domain decisions.
- Use automated formatting and test suites for relevant services.

### Accessibility and usability
- Customer interfaces should support readable layouts, keyboard access where applicable, and clear error feedback.
- Mobile interfaces should handle network and loading states safely.

## Confirmed Phase 1 requirements

### Customer discovery and authentication
- Public visitors may browse listings without an account.
- Public discovery must not expose private customer or operator contact data.
- The initial authentication options are email/password and phone/SMS OTP.
- Account-based actions must require an authenticated and active user.
- Password reset and OTP abuse controls are required before public release.

### Request-and-confirm bookings
- An authenticated customer may submit a booking request for an approved listing and selected availability.
- A request must include the desired dates or service instance, participant count, and customer contact details required for fulfillment.
- The operator may accept or reject a request through an authorized operator workflow.
- The customer may cancel an allowed request according to policy.
- Every status transition must record the actor, timestamp, previous status, new status, and reason where applicable.
- Initial statuses are: `draft`, `pending`, `confirmed`, `rejected`, `cancelled_by_customer`, `cancelled_by_operator`, and `completed`.
- `draft` is client-side only unless server persistence is later approved.

### Availability
- Availability must be represented as operator-controlled periods or instances.
- A listing cannot be confirmed beyond its available capacity or approved business rules.
- The initial implementation must prevent duplicate or conflicting confirmations for the same capacity.

### Payments
- No payment-processing, settlement, or refund integration is included in the approved scope.
- The system must not display a confirmed payment state until a policy and provider are approved.

### Security and privacy
- Phone numbers and email addresses are sensitive account fields and must not appear unnecessarily in public responses.
- Booking data is accessible only to the customer, authorized operator staff for that operator, and authorized platform staff.
- Authentication and authorization failures must not reveal whether an account or listing exists.

## Additional confirmed Phase 1 requirements

### Cancellation
- The initial platform should use a single standard cancellation-policy framework rather than operator-specific rules.
- A platform administrator or approved policy service must define the exact cancellation deadlines and consequences before implementation.
- The system must display the applicable cancellation terms before a customer submits a request.

### Currency and market
- Listing and booking currency displays use Tanzanian shilling (TZS) during the initial market phase.
- Destination coverage begins in Northern Tanzania; exact supported locations must be configuration or market data, not hard-coded assumptions.

### Operator onboarding
- Formal identity and business verification is deferred for the initial discovery baseline.
- Operators may enter provisional onboarding data, but the platform must not represent listings as independently verified until a verification workflow is approved.
- Operator activation, verification status, and evidence fields must remain separate from public listing data.

## Explicitly deferred decisions
- Payment-provider selection and future PCI scope.
- Identity verification and KYC requirements.
- Exact cancellation/refund/dispute rules.
- Operational support hours and service-level objectives.
- Localization and accessibility compliance targets.
