# Public Data Models & Domain Separation

The backend strictly separates **SQLAlchemy ORM persistence models** (`backend/app/db/models.py`) from **public Pydantic API schemas** (`backend/app/schemas/*.py`). Frontends must rely exclusively on the public JSON contracts documented here and in [`openapi.yaml`](./openapi.yaml).

## 1. Curriculum Entities

### `ImplementationStatus` (Enum)
- `"full"`: Complete structured lesson, deterministic simulator, interactive visualization trace, practice problems with tests, rubric-backed assessments, and AI tutoring.
- `"guided"`: Structured lesson, rubric-backed assessments, practice problem(s) (except foundational conceptual-only topics), and AI tutoring; **no deterministic simulator** (`capabilities.simulator = false`).
- `"catalog_only"`: Indexed in curriculum with category, difficulty, prerequisites, learning objectives, and summary; supports AI tutoring (`capabilities.tutor = true`), but **no dedicated lesson, simulator, practice problem, or standalone assessment**.

### `TopicCapabilities`
```json
{
  "lesson": true,
  "simulator": true,
  "visualization": true,
  "practice_problems": true,
  "assessment": true,
  "tutor": true,
  "deterministic_verification": true
}
```
> **Client Rule:** Always check `topic.capabilities` before rendering Lesson, Visualizer, Practice, or Assessment tabs. Do not assume every catalog topic has a simulator.

## 2. Session Entities

- `LearningMode`: `"teaching" | "guided" | "practice" | "debugging" | "revision" | "deep_dive"`
- `LearnerLevel`: `"beginner" | "intermediate" | "advanced"`
- `SessionStatus`: `"active" | "completed"`
- `SupportedLanguage`: `"python" | "javascript" | "cpp" | "java"`

## 3. Structured Lesson Entities

- `LessonSectionSchema.kind`: `"what" | "why" | "problem_solved" | "internals" | "when_to_use" | "complexity" | "common_mistakes" | "application"`
- `KnowledgeCheckSchema.question_type`: `"mcq" | "short_answer" | "trace"`

## 4. Tutor Message Entities

- `PedagogicalIntent`: `"explain" | "question" | "hint" | "correct" | "compare" | "demonstrate" | "assess" | "redirect"`
- `SuggestedAction.action_type`: `"run_simulation" | "open_lesson" | "try_practice_problem" | "request_hint" | "take_assessment" | "switch_mode" | "retry_step"`

## 5. Practice & Submission Entities

- `SubmissionStatus`:
  - `"accepted"`
  - `"wrong_answer"`
  - `"runtime_error"`
  - `"compilation_error"`
  - `"time_limit_exceeded"`
  - `"memory_limit_exceeded"`
  - `"evaluation_unavailable"`
- Hidden test cases (`is_hidden = true`) are stored in `test_cases` server-side only and **never** returned in `ProblemDetail` or `SubmissionResponse`. Only aggregate `hidden_passed_count` and `hidden_total_count` are exposed.

## 6. Assessment Entities

- `QuestionType`: `"conceptual" | "mcq" | "code_tracing" | "complexity_analysis" | "code_implementation" | "debugging" | "application"`
- `evaluated_by`: `"deterministic" | "semantic_ai" | "hybrid" | "rubric_fallback"`
- Server-side `answer_key` is stored on `assessments` and stripped from `AssessmentPublicResponse`.

## 7. Progress & Mastery Entities

- `MasteryLevel`: `"not_started" | "in_progress" | "practicing" | "proficient" | "mastered"`
- **Mastery Progression Rules:**
  - Opening a session or completing a lesson sets `in_progress` (never `mastered`).
  - Attempting simulations/practice/assessments sets `practicing`.
  - Reaching `>= 0.70` assessment score or completing lesson + solving a practice problem sets `proficient`.
  - `"mastered"` requires: lesson completed (when supported) **AND** best assessment score `>= 0.80` (with average `>= 0.65`) **AND** `>= 1` accepted practice problem (when supported). `catalog_only` topics cannot automatically become `mastered`.

## 8. Persistence Schema Overview (18 Tables)

`users`, `auth_tokens`, `categories`, `topics`, `topic_prerequisites`, `learning_objectives`, `lessons`, `problems`, `test_cases`, `learning_sessions`, `session_messages`, `simulations`, `submissions`, `assessments`, `assessment_answers`, `topic_progress`, `mastery_records`, `learning_events`.
