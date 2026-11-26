# System Architecture

## Proposed architecture
TALIVA will use a modular client/server architecture:

- Flutter mobile application for travelers.
- Django REST Framework API for shared domain and data services.
- Responsive operator dashboard for tour operator workflows.
- Responsive administrative dashboard for platform governance.
- Relational database for transactional records.
- Optional object storage for approved media and document files.
- Identity and secrets management through environment-specific infrastructure.

```mermaid
flowchart LR
    M[Flutter Mobile App] --> API[Django REST Framework API]
    O[Operator Dashboard] --> API
    A[Admin Dashboard] --> API
    API --> DB[(Relational Database)]
    API --> OBJ[Approved Object Storage]
    API --> JOBS[Background Jobs - future]
```

## Service boundaries
The initial implementation should remain a well-structured monolith unless a confirmed operational need demonstrates that independent services are preferable.

Recommended backend organization:
- `config/` — Django project configuration.
- Domain apps — users, catalog, bookings, operators, administration, and notifications, introduced when their use cases are approved.
- Shared serializers and API helpers — only when used across multiple domain areas.

## Backend conventions
- Django REST Framework function-based views use `@api_view`.
- Business rules should be separated from transport concerns where practical.
- Database migrations are required for model changes.
- API endpoints should enforce authentication and object-level authorization.

## Security boundaries
- Reject public access to operator and administrative capabilities.
- Keep secrets outside source code.
- Validate and sanitize uploads.
- Use approved CORS, CSRF, and cookie policies for deployed web clients.
- Add rate limiting and audit logging before public release.

## Deployment principle
Development, staging, and production configuration must be separated. Production services and infrastructure will not be configured during the foundation phase.
