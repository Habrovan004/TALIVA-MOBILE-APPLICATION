# TALIVA Backend

Foundation implementation for the Django REST Framework API.

Phase 2 currently provides environment-based configuration, DRF security defaults, and a public versioned health endpoint. Domain models and business features have not been implemented yet.

## Local setup

```sh
cd taliva_backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `DJANGO_SECRET_KEY` to a generated local value in `.env`; never commit `.env`.

## Verification

```sh
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test tests.test_health -v 2
```

The public liveness endpoint is `GET /api/v1/health/`.

## Authentication foundation

Available session-based endpoints:

- `POST /api/v1/auth/register/`
- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/logout/`
- `GET /api/v1/auth/me/`

The initial role choices are `customer`, `operator`, `staff`, and `admin`. Registration creates a customer role. Elevated roles must be assigned only through controlled administrative processes.

## Verification

```sh
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test tests.test_health tests.test_accounts -v 2
```
