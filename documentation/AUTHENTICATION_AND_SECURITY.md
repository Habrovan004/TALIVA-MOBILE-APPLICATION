# Authentication and Security

## Current implementation

Django session authentication is used for browser-style dashboard access.

Public registration creates a `CUSTOMER` account and starts a session. Protected endpoints require Django authentication and appropriate permissions.

## Planned Flutter strategy

Flutter will use JWT access and refresh credentials for API authentication. Mobile tokens must be stored in secure platform storage, not shared preferences or plain local files.

JWT expiration and refresh handling will be implemented after PostgreSQL and account activation foundations are stable.

Browser dashboards will retain cookie-based sessions and require CSRF protection. CSRF mechanisms must not be blindly applied to Flutter bearer-token requests.

## Implemented security controls

- Public registration cannot assign elevated roles.
- Session cookies are HTTP-only.
- Session and CSRF cookie security attributes are environment-configurable.
- Sessions have an explicit configured lifetime.
- Login errors use a generic invalid-credentials response.

## Password reset implementation

Password reset requests use Django signed tokens and an environment-configurable one-hour default expiration.

Requests return a generic success response regardless of whether an active account matches. Reset messages are sent through the configured Django email backend and failures are not exposed to API callers.

## Remaining work

- Flutter email verification and activation journey.
- Secure password reset.
- Login attempt throttling.
- JWT access/refresh credentials.
- Secure token revocation after account or role changes.
- Controlled role assignment and audit logging.

## Implemented Phase B controls

- Public registration creates an inactive customer account.
- Signed, expiring email activation links activate accounts.
- Activation links are one-time and resend requests are rate-limited.
- Public resend responses do not disclose whether an email belongs to an account.
- Password reset uses signed, expiring tokens and generic responses.
- Inactive/deactivated accounts cannot authenticate.
- Login is limited to five attempts per minute per anonymous IP.
- Account deactivation ends the user session and increments a session version.
- Administrator-only reactivation rejects unverified accounts.
- Django admin login requires staff or superuser status.
- Role changes require administrator permission and create immutable audit records.
- Operator role assignment is blocked until an application and membership workflow exists.

## Flutter JWT strategy

Flutter uses bearer access and refresh tokens at `/api/v1/auth/mobile/token/`.

- Access tokens expire after 15 minutes by default.
- Refresh tokens expire after 30 days by default.
- Refresh token rotation and blacklist-after-rotation are enabled.
- Flutter must store credentials in secure platform storage.
- Mobile logout blacklists the refresh token.

JWT protection is not CSRF-dependent. Bearer tokens must be sent by the Flutter client and never stored in ordinary preferences or plain files.

## Browser dashboard strategy

Dashboards use Django cookie sessions and CSRF protection.

- Session cookies are HTTP-only.
- Secure and SameSite attributes are environment-configurable and must be enabled for HTTPS production.
- Sessions expire after eight hours by default and reset on activity.
- Authentication and role changes rotate session state.

## Future SMS OTP integration

Tanzania-compatible options should be evaluated based on coverage, sender ID, delivery reliability, regional delivery reports, and contract terms. Common candidates include Africa's Talking and Twilio, subject to current product approval and provider verification.

Initial integration requirements are:

- Environment-only provider credentials.
- Signed or encrypted one-time codes with short expiry.
- Per-number and per-IP throttling.
- One-time use and failed-attempt limits.
- Generic delivery responses.
- Retry and cancellation controls.
- Audit records without storing raw OTP values.

SMS is not implemented in the current phase.
