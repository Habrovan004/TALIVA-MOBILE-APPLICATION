# Environment Setup

## Local backend

Create `taliva_backend/.env` from `.env.example`. Never commit `.env` or display its secret values.

The local Django secret key should be generated cryptographically and stored only in `.env`.

## Database

The application uses PostgreSQL with these environment variables:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

The confirmed local target is PostgreSQL `taliva_dev` with the `postgres` role unless a dedicated least-privileged role is created later.

Automated Django tests use an isolated SQLite test database. This keeps unit/API tests independent of the local PostgreSQL service.

Before first application migrations, set the real local PostgreSQL password and ensure the `taliva_dev` database exists.

Phase A is complete: `taliva_dev` exists, Django connects successfully, and all current migrations have been applied.

The real local PostgreSQL password remains environment-only and must not be committed or copied into documentation.

## Email

Local development uses Django's console email backend by default, so verification and reset emails appear in the server terminal instead of being delivered externally.

Production email settings are environment-based. SMTP credentials must be supplied through a secret manager or environment variables, never source control.

The development default is Django's console email backend. It writes complete
email messages to the backend terminal and does not deliver them to an inbox.
For real delivery, set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`,
configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
and choose TLS or SSL according to the mail provider. Do not commit provider
credentials.

Customer activation emails use the browser confirmation page at
`/accounts/activate/?token=...`. Configure its base URL with
`TALIVA_PUBLIC_BASE_URL`; Django appends the route and token. For local use on
the backend PC, set `TALIVA_PUBLIC_BASE_URL=http://localhost:8000`. `localhost`
on an Android phone refers to the phone itself, so it cannot reach the backend
running on the PC. For physical-device testing, set the PC's current LAN address
in configuration, for example `TALIVA_PUBLIC_BASE_URL=http://<PC-LAN-IP>:8000`,
add that address to `DJANGO_ALLOWED_HOSTS`, and run Django bound to all local
interfaces with `python manage.py runserver 0.0.0.0:8000`. The phone and PC must
be able to reach each other on the network, and the PC firewall must allow the
port.

For deployment, set `TALIVA_PUBLIC_BASE_URL=https://<actual-backend-domain>`
and include that actual host in `DJANGO_ALLOWED_HOSTS`. Terminate TLS for this
host at the deployment's HTTPS server or reverse proxy. No TALIVA domain is
assumed here. The Flutter `taliva:///activate?token=...` route and the existing
API activation endpoint remain available as alternatives.

Activation credentials are never rendered as visible page text or logged by
the Django activation view. Because the email URL carries the signed token as a
query parameter, configure the HTTPS proxy/access logger to omit query strings
(log `$uri`, not `$request_uri` or the full request line) for this route.

## Security cookies

For local HTTP development:

- Secure session and CSRF cookies remain false.

For HTTPS production:

- Set secure session and CSRF cookies to true.
- Use an appropriate HTTPS-origin SameSite policy.
- Keep session cookies HTTP-only.
- If HTTPS terminates at a trusted reverse proxy, set
  `DJANGO_TRUST_X_FORWARDED_PROTO=true` only when that proxy strips any incoming
  `X-Forwarded-Proto` header and sets its own value.
