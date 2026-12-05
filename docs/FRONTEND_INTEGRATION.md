# Frontend Integration Guide (`/api/v1`)

This document is the complete contract for building an independent frontend (React, Next.js, Vue, mobile, etc.) against the AI Tutor DSA Learning Platform backend **without needing to inspect backend Python source code**.

---

## 1. Backend Setup & Base URL

- **Default Local Base URL:** `http://localhost:8000`
- **API Prefix:** `/api/v1` (all canonical routes start with `/api/v1/...`)
- **OpenAPI Spec & Docs:**
  - `GET /openapi.json`
  - `GET /docs` (Swagger UI)
  - `GET /redoc` (ReDoc)
  - Static YAML contract: [`docs/openapi.yaml`](./openapi.yaml)

### Running Backend Locally Without an External AI API Key

A frontend developer can run the full backend locally with zero external API keys using `AI_PROVIDER=mock`:

```bash
cd backend
uv sync --dev
AI_PROVIDER=mock CODE_EXECUTION_MODE=local_restricted uv run uvicorn app.main:app --reload --port 8000
```

- On startup, SQLite (`./ai_tutor.db`) is automatically initialized and seeded with 14 categories, 142 DSA topics, 207 prerequisite links, 61 structured lessons, and 55 practice problems (142 test cases).
- For production or untrusted traffic, keep `CODE_EXECUTION_MODE=disabled` (safe default) or configure `CODE_EXECUTION_MODE=docker` with `backend/Dockerfile.sandbox`.

---

## 2. Authentication & Ownership Flow

- **Token Format:** Opaque bearer token (`ait_...`) passed in every authenticated request:
  ```http
  Authorization: Bearer ait_...
  ```
  *(Alternative header also accepted: `X-Learner-Token: ait_...`)*

### Onboarding Options

1. **Instant Guest Session (Recommended on First Visit):**
   Call `POST /api/v1/auth/guest` with `{ "display_name": "Guest Learner", "preferred_language": "python", "learner_level": "beginner" }`. Persist `access_token` in `localStorage` or memory.
2. **Registered Account:**
   - `POST /api/v1/auth/register` (`username`, optional `email`, `password >= 8 chars`, `display_name`, `preferred_language`, `learner_level`)
   - `POST /api/v1/auth/login` (`username` or `email`, `password`)
3. **Session Verification:**
   - `GET /api/v1/auth/me` returns the active `UserProfile`. If `401 UNAUTHORIZED` is returned, clear the cached token and prompt login or call `/auth/guest`.

### Which Operations Require Auth vs Public

- **Public (No Auth Required):**
  - `GET /api/v1/health`, `GET /api/v1/config`
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/guest`
  - `GET /api/v1/categories`, `GET /api/v1/topics`, `GET /api/v1/topics/{topic_id}*`
  - `GET /api/v1/lessons/{lesson_id}`
  - `GET /api/v1/problems`, `GET /api/v1/problems/{problem_id}`
  - `GET /api/v1/code/languages`
- **Requires Bearer Auth (`401` if missing, `403` if owned by another user):**
  - `GET /api/v1/auth/me`
  - `POST/GET/PATCH/DELETE /api/v1/sessions*`, `POST /api/v1/sessions/{id}/complete`
  - `POST /api/v1/sessions/{id}/lessons/{lesson_id}/start` and `/complete`
  - `GET/POST /api/v1/sessions/{id}/messages`, `POST /api/v1/sessions/{id}/messages/stream`
  - `POST /api/v1/sessions/{id}/assessments`, `GET/POST /api/v1/assessments/{id}*`
  - `POST /api/v1/problems/{id}/submissions`, `GET/POST /api/v1/submissions/{id}*`
  - `GET /api/v1/users/me/*`
  - `POST /api/v1/code/run`, `POST /api/v1/code/submit`
- **Optional Bearer Auth:**
  - `POST/GET /api/v1/simulations*`: Works unauthenticated for public algorithm demos; if created with a Bearer token, ownership is bound to that user (`403` for other users).

---

## 3. CORS Configuration

- Configured via `ALLOWED_ORIGINS` env var (default `http://localhost:5173,http://127.0.0.1:5173`).
- Allowed methods: `GET`, `POST`, `PATCH`, `DELETE`, `OPTIONS`.
- Allowed headers: `Content-Type`, `Authorization`, `X-Request-ID`, `X-Learner-Token`.
- Cookies are not used (`allow_credentials=false`). Always send `Authorization: Bearer <token>`.

---

## 4. API Versioning & Response Envelopes

All REST endpoints under `/api/v1` wrap JSON payloads in `ApiResponse<T>` or `ApiErrorResponse`:

- **Success:** `{ success: true, data: T, meta: { request_id, timestamp, pagination } }`
- **Error:** `{ success: false, error: { code, message, details }, meta: { request_id, timestamp, pagination } }`
- **SSE Stream:** `POST /api/v1/sessions/{session_id}/messages/stream` emits raw SSE frames (`event:` + `data:`), **not** wrapped in `ApiResponse`.

---

## 5. TypeScript Contract Definitions

Copy these definitions directly into `src/types/api.ts`:

```typescript
export type ApiLanguage = 'python' | 'javascript' | 'cpp' | 'java';
export type LearnerLevel = 'beginner' | 'intermediate' | 'advanced';
export type LearningMode =
  | 'teaching'
  | 'guided'
  | 'practice'
  | 'debugging'
  | 'revision'
  | 'deep_dive';
export type ImplementationStatus = 'full' | 'guided' | 'catalog_only';
export type MasteryLevel =
  | 'not_started'
  | 'in_progress'
  | 'practicing'
  | 'proficient'
  | 'mastered';

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface MetaInfo {
  request_id: string;
  timestamp: string;
  pagination: PaginationMeta | null;
}

export interface ApiResponse<T> {
  success: true;
  data: T;
  meta: MetaInfo;
}

export interface ErrorDetail {
  field: string;
  issue: string;
}

export interface ApiErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details: ErrorDetail[];
  };
  meta: MetaInfo;
}

// System & Config
export interface HealthData {
  status: 'ok' | 'degraded';
  version: string;
  environment: string;
  database: { status: string; detail: string };
  ai_provider: { provider: string; model: string; configured: boolean; status: string };
  code_execution: { status: string; detail: string };
  curriculum_topics_count: number;
}

export interface ConfigData {
  api_version: string;
  supported_languages: ApiLanguage[];
  learner_levels: LearnerLevel[];
  learning_modes: LearningMode[];
  featured_topic_id: string;
  features: Record<string, boolean>;
  auth_modes: string[];
  streaming_protocols: { sse: boolean; websocket: boolean };
  code_execution_mode: 'disabled' | 'docker' | 'local_restricted';
}

// Auth
export interface UserProfile {
  user_id: string;
  username: string | null;
  email: string | null;
  display_name: string;
  is_guest: boolean;
  preferred_language: ApiLanguage;
  learner_level: LearnerLevel;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: 'bearer';
  expires_at: string;
  user: UserProfile;
}

// Curriculum
export interface CategorySummary {
  category_id: string;
  name: string;
  description: string;
  order_index: number;
  icon: string;
  topic_count: number;
  implemented_topic_count: number;
}

export interface TopicCapabilities {
  lesson: boolean;
  simulator: boolean;
  visualization: boolean;
  practice_problems: boolean;
  assessment: boolean;
  tutor: boolean;
  deterministic_verification: boolean;
}

export interface TopicSummary {
  topic_id: string;
  category_id: string;
  category_name: string;
  title: string;
  slug: string;
  summary: string;
  difficulty: LearnerLevel;
  implementation_status: ImplementationStatus;
  is_featured: boolean;
  featured_rank: number | null;
  capabilities: TopicCapabilities;
  complexity_time: string;
  complexity_space: string;
  estimated_minutes: number;
  tags: string[];
  prerequisite_ids: string[];
  learning_objectives: string[];
  lesson_count: number;
  problem_count: number;
}

export interface TopicPrerequisiteItem {
  topic_id: string;
  title: string;
  category_id: string;
  difficulty: LearnerLevel;
  implementation_status: ImplementationStatus;
  strength: 'required' | 'recommended';
}

export interface TopicDetail extends TopicSummary {
  prerequisites: TopicPrerequisiteItem[];
  recommended_next_topic_ids: string[];
}

export interface LearningPathNode {
  step_order: number;
  topic_id: string;
  title: string;
  category_id: string;
  difficulty: LearnerLevel;
  implementation_status: ImplementationStatus;
  is_target: boolean;
  relation: 'prerequisite' | 'target' | 'next_step';
}

export interface LearningPathResponse {
  target_topic_id: string;
  nodes: LearningPathNode[];
}

// Lessons
export interface LessonSummary {
  lesson_id: string;
  topic_id: string;
  title: string;
  summary: string;
  difficulty: LearnerLevel;
  estimated_minutes: number;
  order_index: number;
  implementation_status: ImplementationStatus;
  learning_objectives: string[];
}

export interface LessonSection {
  section_id: string;
  kind:
    | 'what'
    | 'why'
    | 'problem_solved'
    | 'internals'
    | 'when_to_use'
    | 'complexity'
    | 'common_mistakes'
    | 'application';
  title: string;
  content: string;
  key_takeaways: string[];
}

export interface LessonExample {
  title: string;
  input: Record<string, unknown>;
  walkthrough_steps: string[];
  output: string;
  complexity_note: string;
}

export interface KnowledgeCheck {
  check_id: string;
  question: string;
  question_type: 'mcq' | 'short_answer' | 'trace';
  options: string[];
  correct_answer: string;
  explanation: string;
}

export interface LessonDetail extends LessonSummary {
  sections: LessonSection[];
  examples: LessonExample[];
  code_blocks: Record<string, string>;
  knowledge_checks: KnowledgeCheck[];
}

export interface LessonProgressResult {
  session_id: string;
  lesson_id: string;
  topic_id: string;
  status: 'started' | 'completed';
  lessons_started: string[];
  lessons_completed: string[];
  topic_progress_status: MasteryLevel;
  updated_at: string;
}

// Sessions
export interface CreateSessionRequest {
  topic_id?: string | null;
  custom_topic?: string | null;
  custom_question?: string | null;
  language?: ApiLanguage;
  learner_level?: LearnerLevel;
  learning_mode?: LearningMode;
  current_lesson_id?: string | null;
}

export interface SessionResponse {
  session_id: string;
  user_id: string;
  topic_id: string | null;
  topic_title: string;
  custom_topic: string | null;
  custom_question: string | null;
  language: ApiLanguage;
  learner_level: LearnerLevel;
  current_lesson_id: string | null;
  learning_mode: LearningMode;
  status: 'active' | 'completed';
  turns_used: number;
  hints_used: number;
  message_count: number;
  lessons_started: string[];
  lessons_completed: string[];
  active_simulation_id: string | null;
  simulator_state: Record<string, unknown> | null;
  misconceptions_observed: string[];
  progress_snapshot: Record<string, unknown>;
  summary: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

// Tutor & SSE
export type PedagogicalIntent =
  | 'explain'
  | 'question'
  | 'hint'
  | 'correct'
  | 'compare'
  | 'demonstrate'
  | 'assess'
  | 'redirect';

export interface DetectedMisconception {
  code: string;
  title: string;
  confidence: number;
  remediation_focus: string;
}

export interface SuggestedAction {
  action_type:
    | 'run_simulation'
    | 'open_lesson'
    | 'try_practice_problem'
    | 'request_hint'
    | 'take_assessment'
    | 'switch_mode'
    | 'retry_step';
  label: string;
  target_id: string | null;
  payload: Record<string, unknown>;
}

export interface TutorReferences {
  topic_id: string | null;
  lesson_ids: string[];
  problem_ids: string[];
  simulation_algorithm_id: string | null;
}

export interface SendMessageRequest {
  content: string;
  code?: string | null;
  language?: ApiLanguage | null;
  mode?: LearningMode | null;
  context?: Record<string, unknown>;
  request_id?: string | null;
}

export interface TutorMessageResponse {
  message_id: string;
  session_id: string;
  role: 'learner' | 'tutor' | 'system';
  content: string;
  mode: LearningMode;
  pedagogical_intent: PedagogicalIntent;
  code_snippet: string | null;
  language: string | null;
  identified_concepts: string[];
  misconceptions: DetectedMisconception[];
  suggested_actions: SuggestedAction[];
  references: TutorReferences;
  is_fallback: boolean;
  fallback_notice: string | null;
  created_at: string;
}

// Simulations
export interface ComplexityMetadata {
  time_best: string;
  time_average: string;
  time_worst: string;
  space: string;
  notes: string;
}

export interface SimulationStepFrame {
  step_index: number;
  operation_performed: string;
  explanation: string;
  variables: Record<string, unknown>;
  data_structure_state: Record<string, unknown>;
  state: Record<string, unknown>;
}

export interface SimulationTraceResponse {
  simulation_id: string;
  algorithm_id: string;
  topic_id: string;
  viz_type: string;
  input: Record<string, unknown>;
  current_step: number;
  total_steps: number;
  current_state: Record<string, unknown>;
  operation_performed: string;
  variables: Record<string, unknown>;
  data_structure_state: Record<string, unknown>;
  explanation: string;
  completion_status: 'ready' | 'in_progress' | 'completed';
  is_completed: boolean;
  complexity_metadata: ComplexityMetadata;
  steps: SimulationStepFrame[];
  is_deterministic: boolean;
  created_at: string;
  updated_at: string;
}

// Practice Problems & Submissions
export interface ProblemSummary {
  problem_id: string;
  topic_id: string;
  title: string;
  difficulty: 'easy' | 'medium' | 'hard';
  supported_languages: ApiLanguage[];
  tags: string[];
}

export interface ProblemDetail {
  problem_id: string;
  topic_id: string;
  title: string;
  difficulty: 'easy' | 'medium' | 'hard';
  description: string;
  constraints: string[];
  examples: Array<{ input: Record<string, unknown>; output: unknown; explanation: string }>;
  hints: string[];
  starter_code: Record<string, string>;
  expected_output_format: string;
  supported_languages: ApiLanguage[];
  function_name: string;
  public_test_count: number;
  hidden_test_count: number;
  tags: string[];
}

export type SubmissionStatus =
  | 'accepted'
  | 'wrong_answer'
  | 'runtime_error'
  | 'compilation_error'
  | 'time_limit_exceeded'
  | 'memory_limit_exceeded'
  | 'evaluation_unavailable';

export interface SubmissionResponse {
  submission_id: string;
  problem_id: string;
  user_id: string;
  session_id: string | null;
  language: ApiLanguage;
  status: SubmissionStatus;
  passed_count: number;
  total_count: number;
  hidden_passed_count: number;
  hidden_total_count: number;
  public_results: Array<{
    case_index: number;
    is_hidden: boolean;
    passed: boolean;
    input: Record<string, unknown> | null;
    expected_output: unknown;
    actual_output: unknown;
    error: string | null;
  }>;
  execution_time_ms: number;
  stdout: string;
  stderr: string;
  error_message: string | null;
  created_at: string;
}

// Assessments
export type QuestionType =
  | 'conceptual'
  | 'mcq'
  | 'code_tracing'
  | 'complexity_analysis'
  | 'code_implementation'
  | 'debugging'
  | 'application';

export interface AssessmentPublicResponse {
  assessment_id: string;
  session_id: string | null;
  topic_id: string;
  title: string;
  difficulty: LearnerLevel;
  status: 'in_progress' | 'completed';
  questions: Array<{
    question_id: string;
    question_type: QuestionType;
    prompt: string;
    options: string[];
    code_snippet: string | null;
    language: string | null;
    max_score: number;
    rubric_dimensions: string[];
  }>;
  overall_score: number | null;
  understanding_level: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface AssessmentResultsResponse {
  assessment_id: string;
  topic_id: string;
  status: 'in_progress' | 'completed';
  overall_score: number;
  total_earned: number;
  total_possible: number;
  understanding_level: string;
  summary_feedback: string;
  results: Array<{
    question_id: string;
    question_type: QuestionType;
    is_correct: boolean;
    score: number;
    max_score: number;
    feedback: string;
    misconceptions_detected: Array<Record<string, unknown>>;
    rubric_breakdown: Record<string, unknown>;
    deterministic_checks: Record<string, unknown>;
    evaluated_by: 'deterministic' | 'semantic_ai' | 'hybrid' | 'rubric_fallback';
  }>;
  recommended_next_step: string;
  completed_at: string | null;
}

// Progress & Recommendations
export interface ProgressSummaryResponse {
  user_id: string;
  topics_started: number;
  topics_mastered: number;
  total_sessions: number;
  total_problems_solved: number;
  total_assessments_completed: number;
  topics: Array<{
    topic_id: string;
    topic_title: string;
    category_id: string;
    status: MasteryLevel;
    lessons_started_count: number;
    lessons_completed_count: number;
    sessions_count: number;
    messages_count: number;
    simulations_count: number;
    problems_attempted: number;
    problems_solved: number;
    assessments_completed: number;
    average_assessment_score: number;
    best_assessment_score: number;
    hints_requested: number;
    misconception_counts: Record<string, number>;
    needs_revision: boolean;
    last_activity_at: string;
  }>;
}

export interface RecommendationItem {
  topic_id: string;
  title: string;
  category_id: string;
  difficulty: LearnerLevel;
  reason: string;
  priority: number;
  action_type:
    | 'start_featured'
    | 'revise_weak_topic'
    | 'continue_progress'
    | 'learn_next_topic';
  prerequisites_satisfied: boolean;
}
```

---

## 6. Copyable HTTP Client & SSE Stream Parser (`fetch`)

```typescript
const API_BASE = 'http://localhost:8000/api/v1';

export class ApiClientError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Array<{ field: string; issue: string }> = [],
  ) {
    super(message);
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<{ data: T; meta: MetaInfo }> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const json = await res.json();
  if (!res.ok || !json.success) {
    throw new ApiClientError(
      res.status,
      json?.error?.code ?? 'HTTP_ERROR',
      json?.error?.message ?? `Request failed (${res.status})`,
      json?.error?.details ?? [],
    );
  }
  return { data: json.data as T, meta: json.meta as MetaInfo };
}

export async function streamTutorMessage(
  sessionId: string,
  payload: SendMessageRequest,
  token: string,
  callbacks: {
    onStart?: (ev: { message_id: string; session_id: string; mode: LearningMode }) => void;
    onDelta?: (ev: { message_id: string; delta: string; index: number }) => void;
    onState?: (ev: Record<string, unknown>) => void;
    onComplete?: (ev: {
      message_id: string;
      user_message: TutorMessageResponse;
      tutor_message: TutorMessageResponse;
    }) => void;
    onError?: (ev: { code: string; message: string; retryable: boolean }) => void;
  },
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
    signal,
  });

  if (!res.ok || !res.body) {
    const errJson = await res.json().catch(() => null);
    throw new ApiClientError(
      res.status,
      errJson?.error?.code ?? 'STREAM_INIT_ERROR',
      errJson?.error?.message ?? `Stream failed (${res.status})`,
    );
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary: number;
    while ((boundary = buffer.indexOf('\n\n')) !== -1) {
      const frame = buffer.slice(0, boundary).trim();
      buffer = buffer.slice(boundary + 2);
      if (!frame) continue;

      let eventName = 'message';
      let dataStr = '';
      for (const line of frame.split('\n')) {
        if (line.startsWith('event:')) eventName = line.slice(6).trim();
        else if (line.startsWith('data:')) dataStr += line.slice(5).trim();
      }
      if (!dataStr) continue;
      const parsed = JSON.parse(dataStr);

      if (eventName === 'message_start') callbacks.onStart?.(parsed);
      else if (eventName === 'content_delta') callbacks.onDelta?.(parsed);
      else if (eventName === 'tutor_state') callbacks.onState?.(parsed);
      else if (eventName === 'message_complete') callbacks.onComplete?.(parsed);
      else if (eventName === 'error') callbacks.onError?.(parsed);
    }
  }
}
```

---

## 7. Full End-to-End Learner Journey (13 Steps)

```typescript
// 0. Obtain guest or logged-in token
const { data: auth } = await apiRequest<AuthTokenResponse>('/auth/guest', {
  method: 'POST',
  body: JSON.stringify({ display_name: 'Ada Lovelace', preferred_language: 'python' }),
});
const token = auth.access_token;

// 1. Fetch categories
const { data: categories } = await apiRequest<CategorySummary[]>('/categories');

// 2. Fetch available topics (recommended puts featured Binary Search first)
const { data: topics, meta } = await apiRequest<TopicSummary[]>(
  '/topics?sort_by=recommended&page=1&page_size=20',
);

// 3 & 4. Select Binary Search -> fetch details and learning path
const { data: topic } = await apiRequest<TopicDetail>('/topics/binary_search');
const { data: path } = await apiRequest<LearningPathResponse>('/topics/binary_search/learning-path');

// 5. Create a persistent learning session
const { data: session } = await apiRequest<SessionResponse>(
  '/sessions',
  {
    method: 'POST',
    body: JSON.stringify({
      topic_id: 'binary_search',
      language: 'python',
      learner_level: 'beginner',
      learning_mode: 'guided',
    }),
  },
  token,
);

// 6. Fetch structured lesson & mark started
const { data: lessons } = await apiRequest<LessonSummary[]>('/topics/binary_search/lessons');
const { data: lesson } = await apiRequest<LessonDetail>(`/lessons/${lessons[0].lesson_id}`);
await apiRequest(`/sessions/${session.session_id}/lessons/${lesson.lesson_id}/start`, { method: 'POST' }, token);

// 7 & 8. Send message to tutor and receive streamed SSE deltas
let streamedBuffer = '';
await streamTutorMessage(
  session.session_id,
  { content: 'Why do we check arr[mid] first?', mode: 'guided', request_id: crypto.randomUUID() },
  token,
  {
    onDelta: ({ delta }) => {
      streamedBuffer += delta;
    },
    onComplete: ({ tutor_message }) => {
      console.log('Completed tutor reply:', tutor_message.content);
    },
  },
);

// 9 & 10. Start simulation & step through deterministic trace
const { data: sim } = await apiRequest<SimulationTraceResponse>(
  '/simulations',
  {
    method: 'POST',
    body: JSON.stringify({
      topic_id: 'binary_search',
      session_id: session.session_id,
      input_data: { array: [3, 8, 12, 17, 23, 31, 38, 42, 56], target: 31 },
    }),
  },
  token,
);
const { data: step1 } = await apiRequest<SimulationTraceResponse>(
  `/simulations/${sim.simulation_id}/step`,
  { method: 'POST', body: JSON.stringify({ direction: 'forward' }) },
  token,
);

// 11. Submit a practice problem solution
const { data: problems } = await apiRequest<ProblemSummary[]>('/topics/binary_search/problems');
const { data: submission } = await apiRequest<SubmissionResponse>(
  `/problems/${problems[0].problem_id}/submissions`,
  {
    method: 'POST',
    body: JSON.stringify({
      language: 'python',
      session_id: session.session_id,
      code: 'def binary_search(arr, target):\n    l, r = 0, len(arr) - 1\n    while l <= r:\n        m = (l + r) // 2\n        if arr[m] == target: return m\n        if arr[m] < target: l = m + 1\n        else: r = m - 1\n    return -1',
    }),
  },
  token,
);

// 12. Create & submit an assessment, retrieve graded feedback
const { data: asmt } = await apiRequest<AssessmentPublicResponse>(
  `/sessions/${session.session_id}/assessments`,
  { method: 'POST', body: JSON.stringify({ topic_id: 'binary_search', question_count: 3 }) },
  token,
);
// ...submit answers to `/assessments/${asmt.assessment_id}/answers`

// 13. Fetch updated progress, mastery & next recommendations
const { data: progress } = await apiRequest<ProgressSummaryResponse>('/users/me/progress', {}, token);
const { data: recommendations } = await apiRequest<RecommendationItem[]>('/users/me/recommendations', {}, token);
```

---

## 8. Pagination Guide

Endpoints returning lists with `meta.pagination`:
- `GET /api/v1/topics?page=1&page_size=20` (`page >= 1`, `1 <= page_size <= 200`)
- `GET /api/v1/sessions?page=1&page_size=20` (`1 <= page_size <= 100`)
- `GET /api/v1/problems?page=1&page_size=20` (`1 <= page_size <= 100`)

Use `meta.pagination.has_next` and `meta.pagination.total_pages` to render pagination controls.

---

## 9. Supported Features, Fixtures & Honest Limitations

- **Live Fixture Examples:** See [`docs/examples/`](./examples/) (`topic_response.json`, `create_session.json`, `tutor_message.json`, `simulation_trace.json`, `assessment_result.json`, `tutor_stream_events.txt`).
- **Curriculum Completeness Honesty:**
  - `implementation_status: "full"` (38 topics, led by `binary_search`): Full lesson + simulator + practice + assessment.
  - `implementation_status: "guided"` (23 topics): Structured lesson + assessment + practice (where applicable); `capabilities.simulator` is `false`.
  - `implementation_status: "catalog_only"` (81 topics): Discoverable with prerequisites/objectives and AI tutor Q&A; `capabilities.lesson`, `simulator`, `practice_problems`, and `assessment` are `false`.
- **Code Execution Limitations:**
  - Default `CODE_EXECUTION_MODE=disabled` safely disables arbitrary code execution (`503 EXECUTION_UNAVAILABLE` on `/code/run` & `/code/submit`, `status: "evaluation_unavailable"` on `/problems/{id}/submissions`) unless container isolation (`docker`) or trusted local development (`local_restricted`) is configured.
- **No WebSockets:** Only REST + POST SSE are supported.
- **Rate Limiting:** Single-process in-memory sliding window (`RATE_LIMIT_AI_RPM=30`, `RATE_LIMIT_CODE_RPM=20`).
