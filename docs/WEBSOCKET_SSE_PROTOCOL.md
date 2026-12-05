# Streaming Protocol: Server-Sent Events (SSE) vs WebSockets

## 1. Protocol Support Summary

- **Server-Sent Events (SSE):** **SUPPORTED** via `POST /api/v1/sessions/{session_id}/messages/stream`.
- **WebSockets:** **NOT SUPPORTED.** All real-time tutor responses use HTTP POST + SSE (`text/event-stream`), and all other interactions (simulations, lessons, problems, progress) use standard REST JSON endpoints.

Why POST + SSE instead of native `EventSource` GET?
- Learner messages include multi-line prompts, optional `code` snippets, `language`, `mode`, `context`, and `Authorization: Bearer <token>` headers that exceed URL query limits and should not appear in URLs/logs.
- Therefore, frontend clients **must use `fetch()` with `ReadableStream` (`response.body.getReader()`)** rather than `new EventSource(...)` (standard browser `EventSource` only supports `GET` and does not support custom `Authorization` headers).

---

## 2. Stream Endpoint

- **Method & Path:** `POST /api/v1/sessions/{session_id}/messages/stream`
- **Required Headers:**
  - `Authorization: Bearer <access_token>`
  - `Content-Type: application/json`
  - `Accept: text/event-stream`
- **Request Body:** Identical to `POST /api/v1/sessions/{session_id}/messages`:
  ```json
  {
    "content": "Let's trace low=0 and high=8 for target 31.",
    "mode": "guided",
    "language": "python",
    "code": null,
    "context": {},
    "request_id": "req_optional_idempotency_key"
  }
  ```

---

## 3. Event Format & Lifecycle

Each frame follows the standard SSE wire format:

```text
event: <event_name>
data: <single-line-json>

```

SSE events are **not** wrapped in the `ApiResponse` envelope.

### Event Sequence

1. **`message_start`** (emitted once at start):
   ```json
   {
     "message_id": "msg_06cc7a2c5415",
     "session_id": "sess_dc3e23274ab6",
     "mode": "guided",
     "created_at": "2026-12-05T07:52:28.768963Z"
   }
   ```
2. **`content_delta`** (emitted 1..N times as text streams):
   ```json
   {
     "message_id": "msg_06cc7a2c5415",
     "delta": "Great ",
     "index": 0
   }
   ```
   Frontend appends `delta` to the active assistant message buffer.
3. **`tutor_state`** (emitted once after text generation completes):
   ```json
   {
     "session_id": "sess_dc3e23274ab6",
     "mode": "guided",
     "pedagogical_intent": "hint",
     "identified_concepts": ["Binary Search"],
     "misconceptions": [],
     "suggested_actions": [
       {
         "action_type": "run_simulation",
         "label": "Visualize Execution Step-by-Step",
         "target_id": "binary_search",
         "payload": { "topic_id": "binary_search" }
       }
     ],
     "references": {
       "topic_id": "binary_search",
       "lesson_ids": ["binary_search_core"],
       "problem_ids": ["binary_search_find_target"],
       "simulation_algorithm_id": "binary_search"
     },
     "is_fallback": false,
     "fallback_notice": null
   }
   ```
4. **`message_complete`** (final success event; contains both persisted `user_message` and `tutor_message` records):
   ```json
   {
     "message_id": "msg_06cc7a2c5415",
     "session_id": "sess_dc3e23274ab6",
     "user_message": { "...": "TutorMessageResponse" },
     "tutor_message": { "...": "TutorMessageResponse" }
   }
   ```
5. **`error`** (emitted only if an unrecoverable internal stream failure occurs mid-stream):
   ```json
   {
     "code": "STREAM_ERROR",
     "message": "Tutor stream encountered an unexpected error.",
     "retryable": true
   }
   ```

See [`examples/tutor_stream_events.txt`](./examples/tutor_stream_events.txt) for a complete captured stream output.

---

## 4. Cancellation & Retries

- **Cancellation:** Pass an `AbortController.signal` to `fetch()`. Aborting the request closes the HTTP connection; the backend checks `await request.is_disconnected()` between chunks and aborts generation cleanly without persisting an incomplete assistant message.
- **Retry / Idempotency:** Supply a deterministic UUID in `request_id`. If the network drops before `message_complete` arrives and the server already persisted the reply, retrying with the same `request_id` replays the saved message without creating duplicate records in `GET /api/v1/sessions/{session_id}/messages`.
