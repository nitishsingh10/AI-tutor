# System Architecture & Technical Decisions

## Guiding Principle
> **AI decides how to teach. Verified logic determines what is correct. The policy engine determines what is allowed. The visual engine makes the reasoning observable.**

## Level A vs Level B Strategy
- **Level B Foundation First**: Every capability sits behind stable typed contracts (`LearningModule`, `AIProvider`, `KnowledgeRetriever`, `TutoringPolicyEngine`, `VisualizationSpec`).
- **Level A Competition Lock**: Only `binary_search` (`Promptwars-ps.pdf` Concept Card) is registered as active in the competition deployment. All strict limits (3 turns, 2 hints, 1 clarification, solution reveal, 3 understanding labels, 1 recommendation) are enforced deterministically in Python state—never delegated to LLM prompt compliance alone.

## Multi-Stage Reasoning Pipeline
1. **Context Preparation (`KnowledgeRetriever`)**: Fetches section-tagged Concept Card material and evaluation checkpoints, strictly separated from untrusted learner text.
2. **Input Safety Guard (`InputGuard`)**: Detects empty messages, explicit Show Solution requests vs prompt-injection masquerading as solution requests, and adversarial override patterns.
3. **Primary AI Assessment (`AssessmentEngine`)**: Calls the configured `AIProvider` with strict JSON schema output to evaluate correctness, completeness, checkpoint coverage, and specific misconceptions.
4. **Deterministic Verification (`BinarySearchSimulator`)**: Verifies every objective claim (initial bounds, `mid` indices, `array[mid]` values, boundary updates, final index, inspection count) against the authoritative simulator trace.
5. **Risk-Based Escalation (`CritiqueReviewer`)**: Only when primary AI confidence is low, ambiguous, or contradicts deterministic verification, invokes a second independent critique pass to resolve borderlines without extra latency on clear answers.
6. **Deterministic Policy Transition (`TutoringPolicyEngine`)**: Pure state machine computes permitted `TutorAction`, turn/hint/clarification counters, run completion status, and `UnderstandingLevel`.
7. **Socratic Response & Visualization Planning (`TutorEngine`, `VisualizationPlanner`)**: Generates gap-targeted progressive guidance or summary + policy-safe visual state (never leaking full trace prematurely).
8. **Output Validation**: Enforces schema compliance, absence of mastery percentages, absence of leaked secrets/prompts, and hint/clue safety before persisting session state.

## Provider & Zero-Cost Eligibility Analysis
- **Mistral (`MistralProvider`)**: Supports `https://api.mistral.ai/v1/chat/completions` (e.g. `mistral-small-latest`) as well as configurable `MISTRAL_BASE_URL` for open-weight Mistral models hosted on an eligible no-cost VM (e.g. Ollama / vLLM OpenAI-compatible server). Note: Mistral Studio default free accounts may return HTTP 402 if credits/experiment limits are exhausted; the provider detects `402`/`429`/`5xx` explicitly.
- **Google Gemini Free Tier (`GeminiProvider`)**: Eligible no-cost tier via Google AI Studio (`GEMINI_API_KEY`) for models such as `gemini-3-flash-preview` / `gemini-3.5-flash-lite` / `gemini-4-hydrogen`.
- **OpenAI-Compatible (`OpenAICompatibleProvider`)**: Supports any local or free-tier OpenAI-compatible inference server.
- **Fallback Policy**: Rule-based emergency fallback activates *only* on provider outage/quota/auth failure and sets `is_fallback=True` + transparent UI/API notice; it never replaces live AI tutoring during normal operation.
