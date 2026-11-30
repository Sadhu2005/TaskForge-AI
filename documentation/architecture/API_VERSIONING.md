# API Versioning Standard — TaskForge-AI

## Overview

All backend APIs must follow semantic versioning from the very first release. This ensures backward compatibility, clear migration paths, and predictable client integration.

## Supported API Versions

| Version | Status | Description | Base Path |
|---------|--------|-------------|-----------|
| `/v0` | Experimental / Preview | Early-stage APIs, breaking changes possible without notice | `/api/v0/...` |
| `/v1` | Stable | Production-ready APIs, backward-compatible within v1 | `/api/v1/...` |

## URL Structure

```
/api/<version>/<resource>/<id>
```

### Examples

| Request | Path | Version |
|---------|------|---------|
| List tasks | `GET /api/v1/tasks` | v1 |
| Create task | `POST /api/v1/tasks` | v1 |
| Get task | `GET /api/v1/tasks/{id}` | v1 |
| Experimental feature | `POST /api/v0/experimental/feature` | v0 |

## Versioning Rules

1. **Start with `/v1`** for all new production APIs. Do not skip versions.
2. **Use `/v0`** only for experimental or preview features that may change without notice.
3. **Never modify a released version** — breaking changes require a new version (e.g., `/v2`).
4. **Deprecation policy:** When deprecating a version, support it for at least 6 months and document the migration path.
5. **Header versioning is not used** — version is always in the URL path.

## Backend Route Structure

```
backend/
├── api/
│   ├── v0/              # Experimental API routes
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── experimental.py
│   │   │   └── preview.py
│   │   └── controllers/
│   │       ├── __init__.py
│   │       └── experimental_controller.py
│   ├── v1/              # Stable API routes
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── tasks.py
│   │   │   ├── health.py
│   │   │   └── auth.py
│   │   └── controllers/
│   │       ├── __init__.py
│   │       ├── task_controller.py
│   │       ├── health_controller.py
│   │       └── auth_controller.py
│   ├── __init__.py
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── logging.py
│   │   └── error_handler.py
│   └── dependencies.py
├── core/
├── services/
└── tests/
```

## Response Format

All API responses must follow this standard format:

```json
{
  "success": true,
  "data": { ... },
  "error": null,
  "meta": {
    "version": "v1",
    "timestamp": "2026-11-30T12:00:00Z",
    "request_id": "uuid-here"
  }
}
```

Error response:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input provided",
    "details": { ... }
  },
  "meta": {
    "version": "v1",
    "timestamp": "2026-11-30T12:00:00Z",
    "request_id": "uuid-here"
  }
}
```

## Migration Guide

When introducing a new version (e.g., v2):

1. Keep the old version running (v1 continues to work)
2. Document breaking changes in `documentation/architecture/`
3. Add deprecation headers to old version responses
4. Provide a migration guide for clients

## Enforcement

- CI/CD validates that all API routes follow the `/api/<version>/` pattern
- No unversioned routes are allowed in production code
- All new API endpoints must be added under `/api/v1/` (or `/api/v0/` for experimental)
