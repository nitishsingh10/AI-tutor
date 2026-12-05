# Complete API Reference (`/api/v1`)

All endpoints return the standard [`ApiResponse`](./API_PROTOCOL.md#31-success-envelope-apiresponset) envelope unless otherwise noted (such as `POST /api/v1/sessions/{session_id}/messages/stream`, which returns `text/event-stream`). For full machine-readable schemas, see [`openapi.yaml`](./openapi.yaml).

## A. System & Configuration

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Service health, DB readiness, safe AI provider status, code execution mode, topic count |
| `GET` | `/api/v1/config` | Public | Safe frontend configuration (languages, modes, levels, feature flags, streaming protocols) |

## B. Authentication & Learner Identity

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public | Register user account with username, optional email, password -> returns bearer token |
| `POST` | `/api/v1/auth/login` | Public | Authenticate with username or email + password -> returns bearer token |
| `POST` | `/api/v1/auth/guest` | Public | Create persistent anonymous guest learner -> returns bearer token |
| `GET` | `/api/v1/auth/me` | Bearer | Return authenticated user profile |

## C. Curriculum & Topic Discovery

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/categories` | Public | List all 14 DSA categories with total and implemented topic counts |
| `GET` | `/api/v1/topics` | Public | Search, filter (`category`, `difficulty`, `implementation_status`, `featured`), sort (`recommended`, `curriculum`, `difficulty`, `title`), paginate (`page`, `page_size`) |
| `GET` | `/api/v1/topics/{topic_id}` | Public | Full topic metadata, `capabilities`, `implementation_status`, prerequisites, learning objectives, recommended next topics |
| `GET` | `/api/v1/topics/{topic_id}/prerequisites` | Public | Direct prerequisite topics and strengths (`required` / `recommended`) |
| `GET` | `/api/v1/topics/{topic_id}/learning-path` | Public | Ordered prerequisite -> target -> next-step learning progression DAG |
| `GET` | `/api/v1/topics/{topic_id}/lessons` | Public | List structured lessons available for a topic (`[]` for `catalog_only`) |
| `GET` | `/api/v1/topics/{topic_id}/problems` | Public | List practice problems available for a topic |

## D. Learning Sessions

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/sessions` | Bearer | Create a learning session (supports `topic_id` or `custom_question`/`custom_topic`, `language`, `learner_level`, `learning_mode`) |
| `GET` | `/api/v1/sessions` | Bearer | List authenticated user's sessions (filterable by `topic_id`, `status`; paginated) |
| `GET` | `/api/v1/sessions/{session_id}` | Bearer (Owner) | Get session details, progress snapshot, misconceptions, active simulation state |
| `PATCH` | `/api/v1/sessions/{session_id}` | Bearer (Owner) | Update `language`, `learner_level`, `learning_mode`, or `current_lesson_id` |
| `DELETE` | `/api/v1/sessions/{session_id}` | Bearer (Owner) | Permanently delete session and cascade messages |
| `POST` | `/api/v1/sessions/{session_id}/complete` | Bearer (Owner) | Mark session `completed` and generate completion summary |

## E. Structured Lessons

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/lessons/{lesson_id}` | Public | Fetch full structured lesson (`sections`, `examples`, `code_blocks`, `knowledge_checks`) |
| `POST` | `/api/v1/sessions/{session_id}/lessons/{lesson_id}/start` | Bearer (Owner) | Mark lesson started in session and update topic progress (`in_progress`) |
| `POST` | `/api/v1/sessions/{session_id}/lessons/{lesson_id}/complete` | Bearer (Owner) | Mark lesson completed (never alone marks topic `mastered`) |

## F. AI Tutor Messaging & SSE Streaming

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/sessions/{session_id}/messages` | Bearer (Owner) | Default | Retrieve ordered conversation history for session |
| `POST` | `/api/v1/sessions/{session_id}/messages` | Bearer (Owner) | AI RPM | Send learner message (+ optional `code`, `language`, `mode`, `context`, `request_id`), receive structured tutor reply |
| `POST` | `/api/v1/sessions/{session_id}/messages/stream` | Bearer (Owner) | AI RPM | Send learner message and stream SSE events (`message_start`, `content_delta`, `tutor_state`, `message_complete`, `error`) |

## G. Deterministic Simulations & Visualizations

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/topics/{topic_id}/visualization` | Public | Inspect whether deterministic visualization is supported (`supported: true/false`), default input schema, and sample trace |
| `POST` | `/api/v1/simulations` | Optional Bearer | Create a persisted simulation (`topic_id` or `algorithm_id`, optional custom `input_data`, `session_id`, `start_at_step`) |
| `GET` | `/api/v1/simulations/{simulation_id}` | Optional Bearer (Owner if auth-created) | Retrieve current simulation trace and step pointer |
| `POST` | `/api/v1/simulations/{simulation_id}/step` | Optional Bearer (Owner if auth-created) | Advance (`forward`), rewind (`backward`), or jump (`goto` + `step_index`) |
| `POST` | `/api/v1/simulations/{simulation_id}/reset` | Optional Bearer (Owner if auth-created) | Reset `current_step` back to `0` (`ready`) |

## H. Practice Problems & Submissions

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/problems` | Public | Default | List problems (`topic_id`, `difficulty`, `search`, `page`, `page_size`) |
| `GET` | `/api/v1/problems/{problem_id}` | Public | Default | Fetch problem statement, constraints, public examples, starter code, hints, public/hidden counts (never hidden test inputs) |
| `POST` | `/api/v1/problems/{problem_id}/submissions` | Bearer | Code RPM | Submit solution code (`language`, `code`, optional `session_id`) for test-case evaluation |
| `GET` | `/api/v1/submissions/{submission_id}` | Bearer (Owner) | Default | Retrieve submission evaluation status and public test results |
| `POST` | `/api/v1/submissions/{submission_id}/hint` | Bearer (Owner) | AI RPM | Generate a graduated, non-spoiling hint for a submission |
| `POST` | `/api/v1/submissions/{submission_id}/explain` | Bearer (Owner) | AI RPM | Explain what the submission does, failing reasons, and complexity feedback |

## I. Assessments

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/sessions/{session_id}/assessments` | Bearer (Owner) | Default | Create topic assessment (`difficulty`, `question_types`, `question_count`); answer keys stay server-side |
| `GET` | `/api/v1/assessments/{assessment_id}` | Bearer (Owner) | Default | Retrieve assessment questions and current completion status |
| `POST` | `/api/v1/assessments/{assessment_id}/answers` | Bearer (Owner) | AI RPM | Submit answers for deterministic + semantic rubric grading; updates progress and mastery |
| `GET` | `/api/v1/assessments/{assessment_id}/results` | Bearer (Owner) | Default | Retrieve graded per-question breakdown, misconceptions, score, and understanding level |

## J. Learner Progress, Mastery & Recommendations

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/users/me/progress` | Bearer | Aggregate stats and per-topic progress records |
| `GET` | `/api/v1/users/me/history` | Bearer | Chronological learning event feed (`session_started`, `lesson_completed`, `problem_submitted`, etc.) |
| `GET` | `/api/v1/users/me/recommendations` | Bearer | Ordered topic recommendations (featured Binary Search starter, weak revisions, unlocked prerequisites) |
| `GET` | `/api/v1/users/me/weak-topics` | Bearer | Topics needing revision due to low accuracy, misconceptions, or unsolved attempts |
| `GET` | `/api/v1/users/me/mastery` | Bearer | Topic mastery records with verified criteria and remaining criteria |

## K. Code Execution Sandbox

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/code/languages` | Public | Default | List supported languages (`python`, `javascript`, `cpp`, `java`), runtime availability, and `isolation_level` |
| `POST` | `/api/v1/code/run` | Bearer | Code RPM | Execute arbitrary code snippet with `stdin` (returns `503 EXECUTION_UNAVAILABLE` when `CODE_EXECUTION_MODE=disabled`) |
| `POST` | `/api/v1/code/submit` | Bearer | Code RPM | Convenience alias submitting code to `problem_id` (returns `503` when execution is disabled) |
