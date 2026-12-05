# Teach, Don’t Tell — AI Programming Learning Companion

An extensible, Socratic AI Programming Learning Companion built around the guiding principle:

> **AI decides how to teach. Verified logic determines what is correct. The policy engine determines what is allowed. The visual engine makes the reasoning observable.**

---

## Project Description (<= 150 Words)

Teach, Don’t Tell is an AI-powered Programming Learning Companion that guides learners to understand Binary Search rather than prematurely giving away answers. A backend Learning Orchestrator grounds Generative AI assessment and Socratic tutoring strictly in the official Concept Card. Learner explanations are evaluated across conceptual checkpoints and common misconceptions, then checked against a deterministic Binary Search simulator with risk-based secondary critique for ambiguous cases. A deterministic Tutoring Policy Engine enforces the 3-turn limit, 2-hint progression, 1 neutral clarification cap, Show Solution rules, prompt-injection defense, and 3 understanding labels (*Demonstrated Understanding*, *Developing*, *Getting Started*) plus one personalized next-step recommendation. A spoiler-safe interactive React visualiser aligns every step with the deterministic trace and hint policy, while modular contracts (`LearningModule`, `AIProvider`, `KnowledgeRetriever`) allow future programming concepts to plug in without rewriting the core engine.

*(141 words)*

---

## Technology Stack

- **Backend**: Python 3.13, FastAPI, Pydantic v2, `httpx`, `uvicorn`, `uv`
- **Frontend**: React 19, TypeScript, Vite, Lucide Icons, Vitest + Testing Library
- **AI Providers (Server-Side Only)**:
  - `MistralProvider` (`https://api.mistral.ai/v1` or self-hosted OpenAI-compatible Mistral endpoint)
  - `GeminiProvider` (Google AI Studio free-tier models)
  - `OpenAICompatChatProvider` (Ollama / vLLM / local or free-tier VM inference)
  - Clearly labelled emergency fallback only when the configured provider is unavailable

---

## Architecture Overview

See [docs/architecture.md](docs/architecture.md) and [docs/traceability-matrix.md](docs/traceability-matrix.md) for full details.

1. **Concept & Knowledge Layer (`backend/app/modules/`)**:
   - `LearningModule` contract + `ModuleRegistry` (`binary_search` locked active for competition).
   - `StructuredSectionRetriever` retrieves section-tagged Concept Card chunks with strict `module_id` allowlist and explicit separation from untrusted `<learner_submission>` input.
2. **Multi-Stage Assessment & Verification (`backend/app/engines/assessment.py`, `simulator.py`)**:
   - **Stage 1–2**: Input safety guard (`InputGuard`) + structured JSON AI evaluation identifying correctness, completeness, checkpoints, and misconceptions (`linear_scan`, `mid_calculation_error`, `low_update_error`, `high_update_error`, `incomplete_trace_omission`, etc.).
   - **Stage 3**: Deterministic `verify_binary_search_claims` checks numeric claims (`low`, `high`, `mid` sequence, `array[mid]`, boundary updates, final index `5`, `3` inspected) against the reference simulator.
   - **Stage 4**: Risk-based independent critique pass escalates only when confidence is low or AI/simulator signals conflict.
3. **Deterministic Tutoring Policy Engine (`backend/app/policy/engine.py`)**:
   - Pure state machine enforcing:
     - **Max 3 learner turns** (every submission consumes a turn, including empty, off-topic, prompt-injection, and Show Solution).
     - **Max 2 progressive hints** (if a Turn 1 clarification is used, at most Hint 1 is permitted).
     - **Max 1 neutral clarification** (Turn 1 only, zero clues allowed; does not lower final label).
     - **Show Solution** (plain text or UI button) immediately reveals the worked solution and assigns *Getting Started*.
     - **No 4th turn** (returns HTTP `409` after completion).
     - **Start New Run** resets all session state cleanly.
4. **Socratic Tutoring & Visual Explanation (`tutor.py`, `visualization_planner.py`, `Visualizer.tsx`)**:
   - Clue-leak sanitization blocks accidental spoilers in clarifications/redirects and strips any mastery percentages.
   - `VisualizationSpec` keeps the initial array view spoiler-free (`practice_overview`), allows non-spoiling guided focus on Hints 1–2 (`counts_as_hint=true`), and unlocks interactive step-by-step playback (`full_solution_trace`) only upon completion or reveal.
5. **Security & Privacy**:
   - All API keys remain strictly server-side via environment variables and are redacted from logs (`SecretRedactingFilter`).
   - Anonymous sessions store no student PII; per-session `asyncio.Lock` and `request_id` idempotency prevent race conditions.
   - Optional Python code sandbox (`backend/app/engines/sandbox.py`) uses AST restrictions, `-I -S` isolated subprocess execution, stripped environment, and CPU/memory/time limits.

---

## Local Setup & Running

### 1. Configure Environment (Backend Only)
```bash
cp .env.example .env
# Set AI_PROVIDER=mistral (or gemini / openai_compat) and provide your server-side API key in .env
```

### 2. Run Backend
```bash
cd backend
uv sync --dev
uv run uvicorn app.main:app --reload --port 8000
```

### 3. Run Frontend (Dev)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Unified Production / Container Build
```bash
cd frontend && npm run build
cd ../backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Or build and run via `Dockerfile` (`docker build -t ai-tutor . && docker run -p 8000:8000 --env-file .env ai-tutor`).

---

## Automated Verification

```bash
# Backend lint & 35 unit/integration/security/concurrency tests
cd backend && uv run ruff check app tests && uv run pytest -v

# Frontend tests & production TypeScript build
cd frontend && npm test && npm run build
```

---

## Known Limitations

- **Active DSA Curriculum & Custom Question Support**: Supports Binary Search (default landing module), Two Pointers, Sliding Window, Bubble Sort, Valid Parentheses (Stack), Linked List Reversal, Tree DFS, Graph BFS, 1D Dynamic Programming, and arbitrary custom DSA questions (`POST /api/sessions`), each with dedicated interactive animations.
- **Protected Multi-Language Code Sandbox**: Server-side isolated execution (`POST /api/sandbox/execute`) supporting Python 3, JavaScript (`node --permission`), C++ 17 (`g++`), and Java (`javac`/`java`) with static/AST risky-code blocking, stripped environment, and CPU/time/output limits.
- **In-Memory Session Store**: Anonymous sessions are held in backend memory (`InMemorySessionStore`) for zero-PII simplicity and reset on server restart; a persistent store (e.g. Redis/SQLite) can be swapped behind the store interface.
- **Provider Free-Tier Limits**: Hosted free-tier APIs (Mistral Studio Free Mode / Gemini Free Tier) enforce RPM/RPD/credit caps; when an upstream provider returns `402`/`429`/outage errors, the system switches transparently to its clearly-labelled emergency fallback.
