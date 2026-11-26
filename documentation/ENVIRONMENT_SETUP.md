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

## Security cookies

For local HTTP development:

- Secure session and CSRF cookies remain false.

For HTTPS production:

- Set secure session and CSRF cookies to true.
- Use an appropriate HTTPS-origin SameSite policy.
- Keep session cookies HTTP-only.
