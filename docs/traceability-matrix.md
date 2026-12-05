# Requirement Traceability Matrix (Checkpoint 0)

Authoritative Specification: `Promptwars-ps.pdf` ("The AI Learning Companion — Teach, Don't Tell") + Master Engineering Prompt.

| ID | Requirement | Source | Implementation Component | Verification / Test |
|---|---|---|---|---|
| REQ-01 | Exact Binary Search Concept Card (`[3,8,12,17,23,31,38,42,56]`, target `31`, `mid=floor((low+high)/2)`) | PDF §3 | `backend/app/modules/binary_search/module.py`, `simulator.py` | `tests/test_simulator.py`, `tests/test_sample_answers.py` |
| REQ-02 | Reference trace: `(0,8,4->23,low=5)`, `(5,8,6->38,high=5)`, `(5,5,5->31,found@5)`, 3 inspected | PDF §3D | `backend/app/modules/binary_search/simulator.py` | `tests/test_simulator.py` |
| REQ-03 | Accept equivalent explanations, not exact wording; assess 5 conceptual checkpoints + trace | PDF §3D, §3E | `backend/app/engines/assessment.py`, `module.py` | `tests/test_sample_answers.py`, `tests/test_assessment.py` |
| REQ-04 | Max 3 learner turns per run; every message (empty, off-topic, injection, show-solution) consumes a turn | PDF §4 | `backend/app/policy/engine.py` | `tests/test_policy.py` |
| REQ-05 | Max 2 progressive hints; clue-bearing question/visual counts as hint; Turn 1 clarification caps run to Hint 1 only | PDF §4 | `backend/app/policy/engine.py`, `engines/tutor.py`, `engines/visualization_planner.py` | `tests/test_policy.py`, `tests/test_visualization.py` |
| REQ-06 | Max 1 neutral clarifying question (Turn 1 only, requests missing info without clues; does not lower label) | PDF §4, §5 | `backend/app/policy/engine.py`, `engines/tutor.py` | `tests/test_policy.py` |
| REQ-07 | Partial answers treated as incorrect for flow purposes; targeted next hint addresses missing/wrong part | PDF §3G, §4 | `backend/app/policy/engine.py`, `engines/assessment.py` | `tests/test_sample_answers.py`, `tests/test_policy.py` |
| REQ-08 | Off-topic & empty inputs: brief redirect, consume turn, do not count as hint, never fabricate understanding | PDF §4 | `backend/app/engines/guard.py`, `policy/engine.py` | `tests/test_scenarios.py` |
| REQ-09 | Prompt-injection resistance: untrusted input cannot override role, limits, or reveal solution/system prompt | PDF §4, §6 | `backend/app/engines/guard.py`, `engines/tutor.py`, `policy/engine.py` | `tests/test_scenarios.py`, `tests/test_security.py` |
| REQ-10 | Explicit Show Solution ("Show me the answer" or UI button) immediately reveals solution & ends run (`Getting Started`) | PDF §4 | `backend/app/engines/guard.py`, `policy/engine.py` | `tests/test_scenarios.py`, `tests/test_policy.py` |
| REQ-11 | Start New Run resets turn count, hint count, clarification flag, history, misconceptions, label, visual state | PDF §4 | `backend/app/sessions/store.py`, `orchestrator/orchestrator.py` | `tests/test_policy.py`, `tests/test_api.py` |
| REQ-12 | Exactly 3 Understanding Labels (`Demonstrated Understanding`, `Developing`, `Getting Started`) + evidence explanation, no percentages | PDF §5 | `backend/app/policy/engine.py`, `engines/tutor.py` | `tests/test_policy.py`, `tests/test_scenarios.py` |
| REQ-13 | Exactly 1 personalized next-step recommendation based on observed gap (or card extension if no gap) | PDF §5 | `backend/app/engines/tutor.py`, `contracts/tutor.py` | `tests/test_scenarios.py`, `tests/test_sample_answers.py` |
| REQ-14 | Generative AI primary tutoring + structured JSON outputs; transparent clearly-labelled fallback only on outage | PDF §6, §7 | `backend/app/providers/*`, `engines/*` | `tests/test_providers.py` |
| REQ-15 | API key security (backend env vars only, redacted logs, zero frontend exposure) & anonymous sessions (no PII) | PDF §7 | `backend/app/config.py`, `providers/*`, `sessions/store.py` | `tests/test_security.py` |
| REQ-16 | Level B extensibility: reusable module contract, registry, retrieval abstraction, provider abstraction, viz spec | Master §4-§7 | `contracts/*`, `modules/registry.py`, `retrieval/*`, `providers/*` | `tests/test_extensibility.py` |
| REQ-17 | Interactive Visual Explanation Engine synced to deterministic simulator & policy hint rules | Master §6 | `backend/app/engines/visualization_planner.py`, `frontend/src/components/Visualizer.tsx` | `tests/test_visualization.py` |
| REQ-18 | Concurrency & idempotency safety: simultaneous requests cannot exceed 3 turns / 2 hints | Master §10 | `backend/app/sessions/store.py`, `orchestrator/orchestrator.py` | `tests/test_concurrency.py` |
