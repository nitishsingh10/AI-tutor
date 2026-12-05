# AI Tutor Protocol

The AI Tutor behaves as a patient, topic-aware Socratic programming instructor. Deterministic engines (simulators, sandboxes, rubric matchers) serve as the source of truth for algorithm execution and grading, while the LLM provides pedagogical explanations, questioning, hints, and semantic evaluation.

## 1. Supported Tutoring Modes

Clients can set `learning_mode` when creating/updating a session or override `mode` per message:

| Mode | Pedagogical Behavior |
|---|---|
| `teaching` | Explains what the concept is, why it exists, how it works internally, and checks understanding with one question |
| `guided` | Socratic questioning + graduated hints without prematurely dumping the complete answer |
| `practice` | Evaluates the learner's reasoning/trace against topic invariants and guides verification |
| `debugging` | Inspects `code` + error description to pinpoint bugs (e.g., `low = mid` infinite loop) via concrete trace |
| `revision` | Rapid active-recall quiz on invariants, edge cases, and Big-O trade-offs |
| `deep_dive` | Explores formal invariants, correctness proofs, cache/memory factors, and advanced variants |

## 2. Learner Level Adaptation

`learner_level` (`beginner` | `intermediate` | `advanced`) adjusts explanation depth:
- **Beginner:** Concrete numeric walkthroughs and intuition before formal notation.
- **Intermediate:** Loop invariants, off-by-one guards, and complexity trade-offs.
- **Advanced:** Formal proofs, amortized bounds, and alternative approaches.

## 3. Request Payload (`POST /api/v1/sessions/{session_id}/messages` & `/stream`)

```json
{
  "content": "Why do we set low = mid + 1 instead of low = mid?",
  "code": "while low <= high:\n    mid = (low + high) // 2\n    if arr[mid] < target:\n        low = mid",
  "language": "python",
  "mode": "debugging",
  "context": {
    "active_step": 1,
    "lesson_section": "common_mistakes"
  },
  "request_id": "msg_client_uuid_001"
}
```

## 4. Structured Response Fields (`TutorMessageResponse`)

- `pedagogical_intent`: `"explain" | "question" | "hint" | "correct" | "compare" | "demonstrate" | "assess" | "redirect"`
- `identified_concepts`: Concept tags reinforced or discussed.
- `misconceptions`: Detected domain misconceptions (`{ code, title, confidence, remediation_focus }`).
- `suggested_actions`: Frontend UI action chips (`run_simulation`, `open_lesson`, `try_practice_problem`, `take_assessment`, etc.).
- `references`: Related `topic_id`, `lesson_ids`, `problem_ids`, and `simulation_algorithm_id`.
- `is_fallback` & `fallback_notice`: Explicitly `true` with an explanatory banner string whenever the configured AI provider (`Mistral`, `Gemini`, `OpenAI-compatible`) returned an error/timeout/quota failure and deterministic educational fallback handled the turn.

## 5. Prompt-Injection Defense & Grounding

- All learner messages and code snippets are delimited inside `<learner_message>` and `<learner_code>` tags with explicit untrusted-data isolation.
- Deterministic `InputGuard` intercepts adversarial override/prompt-extraction strings prior to AI invocation and responds with `pedagogical_intent: "redirect"`.
- Completed messages are stored in `session_messages`, and `request_id` ensures duplicate retries never double-persist turns.
