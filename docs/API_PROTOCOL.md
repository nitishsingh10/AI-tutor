# API Protocol Overview (`/api/v1`)

This document defines the canonical HTTP/JSON + SSE protocol between the AI Tutor DSA Learning Platform backend and any independent frontend client (web, mobile, or CLI).

## 1. Base URL & Versioning

- **Local Development Base URL:** `http://localhost:8000`
- **API Version Prefix:** `/api/v1`
- **OpenAPI / Interactive Docs (enabled when `ENABLE_SWAGGER_DOCS=true`):**
  - OpenAPI 3.1 JSON: `GET /openapi.json`
  - Swagger UI: `GET /docs`
  - ReDoc: `GET /redoc`
  - Repository Specification File: [`docs/openapi.yaml`](./openapi.yaml)

> **Backward-Compatibility Note:** Unversioned `/api/*` routes remain mounted (`include_in_schema=False`) strictly for legacy v0 client compatibility. **All new frontend integrations must use `/api/v1/*`.**

---

## 2. Transport & Content Types

- **Standard REST Operations:** `application/json` UTF-8 request and response bodies.
- **AI Tutor Streaming:** Server-Sent Events (`text/event-stream`) over `POST /api/v1/sessions/{session_id}/messages/stream`.
- **WebSockets:** Not supported (see [`WEBSOCKET_SSE_PROTOCOL.md`](./WEBSOCKET_SSE_PROTOCOL.md)).

---

## 3. Standard JSON Response Envelopes

### 3.1 Success Envelope (`ApiResponse<T>`)

Every non-streaming JSON `2xx` response uses:

```json
{
  "success": true,
  "data": {},
  "meta": {
    "request_id": "req_98d6c194fcd6",
    "timestamp": "2026-12-05T07:52:58Z",
    "pagination": null
  }
}
```

### 3.2 Paginated Success Envelope

List endpoints (`GET /api/v1/topics`, `GET /api/v1/sessions`, `GET /api/v1/problems`) populate `meta.pagination`:

```json
{
  "success": true,
  "data": [],
  "meta": {
    "request_id": "req_example123",
    "timestamp": "2026-12-05T07:52:58Z",
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 142,
      "total_pages": 8,
      "has_next": true,
      "has_prev": false
    }
  }
}
```

### 3.3 Error Envelope (`ApiErrorResponse`)

Every `4xx`/`5xx` response on `/api/v1/*` uses:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "details": [
      {
        "field": "topic_id",
        "issue": "Unknown topic identifier."
      }
    ]
  },
  "meta": {
    "request_id": "req_example123",
    "timestamp": "2026-12-05T07:52:58Z",
    "pagination": null
  }
}
```

> **Note:** SSE streams (`text/event-stream`) do **not** wrap streamed events in the `ApiResponse` JSON envelope. Pre-stream validation/auth errors still return `ApiErrorResponse` JSON with standard HTTP status codes (`401`, `403`, `404`, `409`, `422`, `429`).

---

## 4. Authentication & Resource Ownership

- **Header:** `Authorization: Bearer <access_token>` (alternatively `X-Learner-Token: <access_token>`).
- **Obtaining a Token:**
  - Account registration: `POST /api/v1/auth/register` -> returns `{ access_token, token_type, expires_at, user }`
  - Account login: `POST /api/v1/auth/login` -> returns `{ access_token, token_type, expires_at, user }`
  - Frictionless guest onboarding: `POST /api/v1/auth/guest` -> creates a persistent guest learner row and returns `{ access_token, ... }`
- **Public Endpoints (no auth required):**
  - `GET /api/v1/health`, `GET /api/v1/config`
  - `GET /api/v1/categories`, `GET /api/v1/topics`, `GET /api/v1/topics/{topic_id}*`
  - `GET /api/v1/lessons/{lesson_id}`
  - `GET /api/v1/problems`, `GET /api/v1/problems/{problem_id}`
  - `GET /api/v1/code/languages`
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/guest`
- **Authenticated & Owner-Scoped Endpoints (`401` if unauthenticated, `403` if owned by another user):**
  - `GET /api/v1/auth/me`
  - All `/api/v1/sessions*` routes (sessions, messages, lesson progress, assessments)
  - `GET /api/v1/assessments/{assessment_id}*`, `POST /api/v1/assessments/{assessment_id}/answers`
  - `POST /api/v1/problems/{problem_id}/submissions`, `GET /api/v1/submissions/{submission_id}*`
  - `GET /api/v1/users/me/*`
  - `POST /api/v1/code/run`, `POST /api/v1/code/submit`
- **Simulations (`/api/v1/simulations*`):**
  - Accept optional authentication. If created while authenticated, ownership is bound to `user_id` (`403` for other users). If created unauthenticated (e.g., public playground demo), the simulation is accessible by its `simulation_id`.

---

## 5. Request Correlation (`X-Request-ID`) & Idempotency

- Clients may send `X-Request-ID: <string>` on any request; the server echoes it in the `X-Request-ID` response header and `meta.request_id` (or generates `req_<12hex>`).
- `POST /api/v1/sessions/{session_id}/messages` and `POST /api/v1/sessions/{session_id}/messages/stream` accept an optional `request_id` string in the JSON body. Retrying a request with the same `request_id` inside the same session returns the existing persisted turn without duplicating learner or tutor messages.

---

## 6. CORS Configuration

Configured via `ALLOWED_ORIGINS` (comma-separated origins, default `http://localhost:5173,http://127.0.0.1:5173`).
- Allowed methods: `GET`, `POST`, `PATCH`, `DELETE`, `OPTIONS`
- Allowed headers: `Content-Type`, `Authorization`, `X-Request-ID`, `X-Learner-Token`
- `allow_credentials`: `false` (bearer tokens travel in headers, not cookies)

---

## 7. Rate Limiting

Expensive AI and code-execution operations enforce sliding-window per-minute limits:
- **AI bucket (`RATE_LIMIT_AI_RPM`, default 30/min):** Tutor messages, SSE streaming, submission hints/explanations, assessment grading.
- **Code execution bucket (`RATE_LIMIT_CODE_RPM`, default 20/min):** `/code/run`, `/code/submit`, `/problems/{id}/submissions`.
- **Default bucket (`RATE_LIMIT_DEFAULT_RPM`, default 120/min):** Auth endpoints.

Exceeding a limit returns HTTP `429` (`RATE_LIMIT_EXCEEDED`) with a `Retry-After` header.
