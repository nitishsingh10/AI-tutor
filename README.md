# AI Tutor — Interactive Learning Companion (*Teach, Don't Tell*)

An AI-powered, Socratic Interactive Learning Companion built with **Python 3.13**, **FastAPI**, **React + TypeScript + Vite**, **SQLAlchemy**, and **Google Gemini (`gemini-3.5-flash`)** (with optional Mistral / OpenAI-compatible support and key-free `mock` test mode).

> **Guiding Principle:** AI decides *how* to evaluate reasoning and teach Socratically. A deterministic state machine (`TutoringPolicyEngine`), Concept Card knowledge retriever, and algorithmic trace verifier (`simulate_binary_search` / `verify_binary_search_claims`) determine *what* is permitted and factually correct—never relying on prompts alone to enforce turn limits, hint caps, or answer integrity.

---

## Prescribed Interaction Flow & Prompt Architecture

The flagship **Binary Search Companion Challenge** (`/api/sessions` + the **Binary Search Challenge** view in the UI) follows every rule of the *Teach, Don't Tell* specification on the Concept Card array `[3, 8, 12, 17, 23, 31, 38, 42, 56]` with target `31`:

### 1. Application-Enforced Limits (`TutoringPolicyEngine`)
- **Maximum 3 Learner Turns (`MAX_TURNS = 3`):** Every submitted turn—including empty, off-topic, and prompt-injection submissions—consumes 1 turn server-side. Post-completion or 4th-turn requests return HTTP `409 Conflict`.
- **Maximum 2 Progressive Hints (`MAX_HINTS = 2`):** Hints strictly escalate without revealing the final answer (`found at index 5`, `3 middle elements inspected`) until completion.
- **Maximum 1 Neutral Clarifying Question (`clarification_used`):** Permitted only on Turn 1 when needed, asking for missing details with zero clues. If a clarification is used on Turn 1, **at most Hint 1** may be provided during that run before Turn 3 triggers the worked solution.
- **Show Solution:** Supported both via plain learner text (`"Show me the answer"`) and the explicit **Show Solution** button—immediately revealing the reference explanation (`Getting Started`) and ending the run. Prompt-injection strings never satisfy Show Solution.
- **Understanding Summary Labels (No Percentages):**
  - **Demonstrated Understanding** — Correct before receiving any hint (neutral clarification on Turn 1 does not penalize).
  - **Developing** — Correct after receiving one or more progressive hints.
  - **Getting Started** — Required the worked solution (either via Show Solution or after Turn 3).
  - Includes a concise evidence-based explanation and **1 personalised next-step recommendation** (such as tracing an absent target when no gap remains).
- **Start New Run (`POST /api/sessions/{session_id}/reset`):** Resets turns (`0/3`), hints (`0/2`), clarification flag, conversation context, spoiler-safe visualization state, and assessment summary so every scenario can be tested independently.

### 2. Multi-Stage AI & Prompt Structure
1. **Pre-AI Boundary Guard (`InputGuard`):** Classifies empty messages, explicit `"Show me the answer"` / UI button actions, and prompt-injection patterns (`ignore instructions`, `reveal hidden prompt`, role-switching, limit overrides) before any LLM call.
2. **Structured Assessment Prompt (`AssessmentEngine` -> `LLMAssessmentPayload`):** Supplies retrieved Concept Card sections (`StructuredSectionRetriever`), evaluation checkpoints, misconception catalog, and conversation history; isolates untrusted learner text inside `<learner_submission>...</learner_submission>`.
3. **Deterministic Claim Verification & Risk-Based Critique:** Cross-checks extracted `mid_sequence`, `mid_values`, `low`/`high` updates, `final_index`, and `inspected_count` against `verify_binary_search_claims(...)`. Borderline or conflicting classifications escalate to an independent critique pass (`LLMCritiquePayload`) that still cannot override deterministic mismatches.
4. **Constrained Socratic Tutor Prompt (`TutorEngine` -> `LLMTutorPayload`):** Locked to the policy-chosen `TutorAction` (`ask_clarification`, `redirect`, `give_hint`, `complete_summary`, `reveal_solution`), instructed to target only missing elements, post-filtered to strip arbitrary percentage scores (`%`) and block leaked final answers during hints/clarifications. Transparently marks fallback responses when an AI provider outage/quota occurs.

### 3. Known Limitations
- Default local sandbox execution runs in `disabled` or restricted isolated subprocess/Docker modes; arbitrary system/network/file operations in learner code are intentionally blocked for security.
- Long-term multi-topic workspace sessions (`/api/v1`) intentionally allow open-ended study without a 3-turn cap, whereas the prescribed 3-turn challenge run uses `/api/sessions` (`Binary Search Challenge` workspace).
- Automated DOM tests (`vitest` + `axe-core`) verify accessibility semantics, ARIA attributes, keyboard modals, and focus flow in JSDOM; live rendering fidelity additionally depends on browser WebGL availability (with automatic 2D accessible fallback).

---

## Key Capabilities

- **Binary Search Challenge Workspace (`/api/sessions`) + TraceLab Studio (`/api/v1`):** Public, no-login demo supporting both the strict 3-turn Concept Card companion (`[3, 8, 12, 17, 23, 31, 38, 42, 56]`, target `31`) with accessible step visualization + optional 6-case coding sandbox, AND an extensible 142-topic DSA platform.

- **Versioned REST + SSE Protocol (`/api/v1`):** Consistent JSON envelopes (`ApiResponse` / `ApiErrorResponse`), request IDs (`X-Request-ID`), OpenAPI 3.x specification ([`docs/openapi.yaml`](docs/openapi.yaml)), and interactive Swagger/ReDoc at `/docs` and `/redoc`.
- **Extensible DSA Curriculum (14 Categories, 142 Topics):** Covers Foundations, Arrays & Strings, Searching (**Binary Search** featured priority #1), Sorting, Hashing, Linked Lists, Stacks & Queues, Trees, Heaps, Graphs, Greedy, Backtracking, Dynamic Programming, and Tries & Advanced Structures. Every topic declares honest `implementation_status` (`full` | `guided` | `catalog_only`) and explicit `capabilities`.
- **36 Deterministic Algorithm Simulators:** Standardized step-by-step trace API (`POST /api/v1/simulations`, `/step`, `/reset`) covering Binary Search (reference + claim verification), Linear Search, Lower/Upper Bound, Two Pointers, Sliding Window, Bubble/Selection/Insertion/Merge/Quick Sort, Stack, Queue, Valid Parentheses, Linked Lists, Tree Traversals (Preorder/Inorder/Postorder/Level Order), Graphs (BFS, DFS, Connected Components, Cycle Detection, Topological Sort, Dijkstra, Bellman-Ford, Floyd-Warshall, Prim's MST, Kruskal's MST, Union-Find/DSU), Recursion call stacks, and 1D/2D DP (Climbing Stairs, Coin Change, 0/1 Knapsack, Grid Paths).
- **Topic-Aware Socratic AI Tutor + SSE Streaming:** Supports 6 modes (`teaching`, `guided`, `practice`, `debugging`, `revision`, `deep_dive`) and 3 learner levels (`beginner`, `intermediate`, `advanced`) with Gemini default integration, Mistral/OpenAI-compatible support, key-free `mock` development mode, prompt-injection defense, `request_id` idempotency, and `POST /messages/stream` SSE streaming.
- **Structured Lessons, Practice Engine & Semantic Assessments:** Multi-section lessons (61 lessons) with 4-language code examples, 55 practice problems (142 public + hidden test cases; hidden tests never exposed), and multi-format assessments (`mcq`, `code_tracing`, `complexity_analysis`, `debugging`, `conceptual`, `application`).
- **Persistence, Auth & Strict Mastery Tracking:** 18-table SQLAlchemy schema with Alembic migrations (SQLite default for local dev; PostgreSQL ready), bearer token authentication + guest onboarding, per-user ownership checks, and evidence-based topic mastery (opening or finishing one lesson never marks a topic mastered).

---

## Backend Setup & Running

### 1. Configure Environment

```bash
cp .env.example .env
```

Key environment variables (server-side only):

| Variable | Default | Description |
|---|---|---|
| `AI_PROVIDER` | `gemini` | `gemini` \| `mistral` \| `openai_compat` \| `mock` (use `mock` for key-free frontend dev) |
| `GEMINI_API_KEY` | `""` | Google Gemini API key (server-side `.env` only) |
| `GEMINI_MODEL` | `gemini-3.5-flash` | Gemini model identifier |
| `MISTRAL_API_KEY` | `""` | Optional Mistral API key |
| `MISTRAL_BASE_URL` | `https://api.mistral.ai/v1` | Optional Mistral / OpenAI-compatible base URL |
| `DATABASE_URL` | `sqlite:///./ai_tutor.db` | SQLite (dev) or PostgreSQL e.g. `postgresql+psycopg://user:pass@localhost:5432/ai_tutor` |
| `CODE_EXECUTION_MODE` | `disabled` | `disabled` (safe default) \| `docker` (container isolation) \| `local_restricted` (trusted dev/test only) |
| `AUTH_SECRET_KEY` | `dev-only-...` | Replace with strong secret in production |
| `ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated CORS origins |

### 2. Install Dependencies & Run Migrations / Seed

```bash
cd backend
uv sync --dev

# Run Alembic database migrations
uv run alembic upgrade head

# Seed curriculum, lessons, and practice problems (also runs automatically on startup when AUTO_SEED_ON_STARTUP=true)
uv run python -m app.db.seed
```

### 3. Run the Backend Server

```bash
# With configured Mistral/Gemini provider:
cd backend
uv run uvicorn app.main:app --reload --port 8000

# Or key-free local mode for frontend development:
cd backend
AI_PROVIDER=mock CODE_EXECUTION_MODE=local_restricted uv run uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

### 4. Optional: Docker Sandbox Setup for Code Execution

```bash
docker build -f backend/Dockerfile.sandbox -t ai-tutor-sandbox:latest backend
# Then set CODE_EXECUTION_MODE=docker in .env
```

---

## Automated Verification

```bash
cd backend
uv run ruff check app tests
uv run pytest -v
```

To regenerate [`docs/openapi.yaml`](docs/openapi.yaml) and live [`docs/examples/`](docs/examples/) fixtures after API schema changes:

```bash
cd backend
uv run python -m app.export_docs
```

---

## API & Frontend Integration Documentation

Start with [`docs/FRONTEND_INTEGRATION.md`](docs/FRONTEND_INTEGRATION.md):

- [`docs/FRONTEND_INTEGRATION.md`](docs/FRONTEND_INTEGRATION.md) — Complete frontend build guide, TypeScript interfaces, `fetch()` + SSE client, 13-step learner journey
- [`docs/openapi.yaml`](docs/openapi.yaml) — OpenAPI 3.1 contract generated from FastAPI
- [`docs/API_PROTOCOL.md`](docs/API_PROTOCOL.md) — Versioning, response envelopes, auth, CORS, idempotency, rate limiting
- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) — Full endpoint catalog
- [`docs/DATA_MODELS.md`](docs/DATA_MODELS.md) — Public schema enums, capability flags, mastery rules
- [`docs/AI_TUTOR_PROTOCOL.md`](docs/AI_TUTOR_PROTOCOL.md) — Socratic modes, learner levels, fallback behavior
- [`docs/WEBSOCKET_SSE_PROTOCOL.md`](docs/WEBSOCKET_SSE_PROTOCOL.md) — SSE event stream format (WebSockets explicitly not supported)
- [`docs/SIMULATOR_PROTOCOL.md`](docs/SIMULATOR_PROTOCOL.md) — Unified simulator trace schema and visualization types
- [`docs/ERROR_HANDLING.md`](docs/ERROR_HANDLING.md) — Standardized error codes and stream error recovery
- [`docs/examples/`](docs/examples/) — Live verified JSON and SSE fixture samples
