# Error Handling Contract

All REST errors under `/api/v1/*` return the standardized `ApiErrorResponse` JSON envelope. Internal stack traces, database connection strings, environment variables, and AI API keys are **never** returned in API error payloads.

## 1. Error Response Schema

```json
{
  "success": false,
  "error": {
    "code": "SIMULATOR_NOT_SUPPORTED",
    "message": "Deterministic simulator is not implemented for 'ternary_search'.",
    "details": []
  },
  "meta": {
    "request_id": "req_a1b2c3d4e5f6",
    "timestamp": "2026-12-05T07:52:58Z",
    "pagination": null
  }
}
```

## 2. Standard Error Codes

| HTTP Status | `error.code` | Meaning & Frontend Action |
|---|---|---|
| `400` | `BAD_REQUEST` | Malformed operation parameters (e.g., missing both `topic_id` and `algorithm_id`). Display `error.message`. |
| `401` | `UNAUTHORIZED` | Missing, malformed, expired, or revoked bearer token (`Authorization: Bearer <token>`). Redirect to login or issue `POST /api/v1/auth/guest`. |
| `403` | `FORBIDDEN` | Authenticated user attempted to read/modify another user's session, assessment, submission, or private simulation. |
| `404` | `NOT_FOUND` | Requested topic, lesson, problem, session, simulation, submission, or assessment ID does not exist. |
| `409` | `USER_ALREADY_EXISTS` | Registration username or email is already taken. Prompt user to choose another or log in. |
| `409` | `SESSION_COMPLETED` | Attempted to send a tutor message to an already completed session. Prompt user to start a new session. |
| `422` | `VALIDATION_ERROR` | Pydantic request validation or simulator input validation failure (e.g., unsorted array passed to Binary Search). Render `error.details[]` (`{ field, issue }`) inline on form fields. |
| `422` | `SIMULATOR_NOT_SUPPORTED` | Topic exists in catalog (`catalog_only` or `guided`) without a deterministic simulator implementation. Disable/hide simulator launch for topics where `capabilities.simulator === false`. |
| `422` | `ASSESSMENT_NOT_SUPPORTED` | Topic is `catalog_only` (`capabilities.assessment === false`). Use Tutor chat instead. |
| `429` | `RATE_LIMIT_EXCEEDED` | Per-minute AI or code-execution quota reached. Respect `Retry-After` header (in seconds) before retrying. |
| `503` | `EXECUTION_UNAVAILABLE` | Public `/code/run` or `/code/submit` called while `CODE_EXECUTION_MODE=disabled` or runtime binary unavailable. Note: `POST /problems/{id}/submissions` still records a submission with `status: "evaluation_unavailable"` (`201 Created`) rather than failing with 503. |
| `500` | `INTERNAL_ERROR` | Unexpected server fault. Log `meta.request_id` for debugging; show generic retry UI. |

## 3. SSE Stream Errors (`POST /api/v1/sessions/{session_id}/messages/stream`)

1. **Before stream starts:** Auth (`401`), ownership (`403`), missing session (`404`), completed session (`409`), validation (`422`), and rate limit (`429`) errors return normal HTTP `ApiErrorResponse` JSON.
2. **During stream:**
   - **AI Provider failure / timeout / quota exhaustion:** The backend switches transparently to its deterministic educational fallback, emits `content_delta` chunks, sets `is_fallback: true` and `fallback_notice` inside `tutor_state` and `message_complete`, and **does not fail the stream**.
   - **Unexpected stream exception:** Emits an SSE `event: error` frame:
     ```text
     event: error
     data: {"code":"STREAM_ERROR","message":"Tutor stream encountered an unexpected error.","retryable":true}
     ```
