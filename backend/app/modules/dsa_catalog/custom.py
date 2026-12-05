"""Dynamic Custom DSA Module supporting any arbitrary DSA question."""

from __future__ import annotations

import uuid
from typing import Any

from app.contracts.module import (
    ConceptCard,
    ConceptSection,
    EvaluationCheckpoint,
    ExtensionActivity,
    HintTemplate,
    LearningModule,
    MisconceptionRule,
    PracticeProblem,
)
from app.modules.dsa_catalog.simulators import (
    simulate_bubble_sort,
    simulate_dp_climbing_stairs,
    simulate_sliding_window,
    simulate_two_pointers,
)


def create_custom_dsa_module(
    question: str,
    topic: str | None = None,
) -> LearningModule:
    """Create a dynamic, grounded LearningModule for any user-provided DSA question."""
    clean_q = question.strip()
    clean_topic = (topic or "").strip() or "Custom DSA Problem"
    mod_id = f"custom_{uuid.uuid4().hex[:10]}"

    # Detect if question can also leverage one of our deterministic timeline simulations
    lower = clean_q.lower()
    viz_steps: list[dict[str, Any]] = [
        {
            "iteration": 1,
            "phase": "Problem Decomposition",
            "state_summary": "Identify inputs, constraints, and edge cases.",
            "decision": f"Analyze: {clean_q[:120]}",
        },
        {
            "iteration": 2,
            "phase": "Core Invariant & Data Structure",
            "state_summary": "Select the optimal DSA pattern and maintain its loop/recursion invariant.",
            "decision": "Trace step-by-step state updates rather than jumping to the output.",
        },
        {
            "iteration": 3,
            "phase": "Termination & Complexity",
            "state_summary": "Verify base/termination conditions plus time and space complexity.",
            "decision": "Confirm edge cases (empty, single element, worst case).",
        },
    ]

    if "bubble" in lower or "sort" in lower:
        viz_steps = [
            {
                "iteration": s["iteration"],
                "phase": f"Pass {s['pass_num']}",
                "state_summary": f"Array: {s['values']}",
                "decision": s["decision"],
            }
            for s in simulate_bubble_sort([29, 10, 14, 37, 13])[:6]
        ]
    elif "two pointer" in lower:
        viz_steps = [
            {
                "iteration": s["iteration"],
                "phase": f"Pointers L={s['left']}, R={s['right']}",
                "state_summary": s["comparison"],
                "decision": s["decision"],
            }
            for s in simulate_two_pointers([1, 3, 5, 8, 11, 14], 19)
        ]
    elif "sliding window" in lower:
        viz_steps = [
            {
                "iteration": s["iteration"],
                "phase": f"Window [{s['window_start']}..{s['window_end']}]",
                "state_summary": s["comparison"],
                "decision": s["decision"],
            }
            for s in simulate_sliding_window([2, 5, 1, 8, 2, 9, 1], 3)
        ]
    elif "dp" in lower or "dynamic programming" in lower or "stair" in lower:
        viz_steps = [
            {
                "iteration": s["iteration"],
                "phase": f"DP Step i={s['active_index']}",
                "state_summary": f"dp = {s['dp']}",
                "decision": s["decision"],
            }
            for s in simulate_dp_climbing_stairs(5)
        ]

    card = ConceptCard(
        module_id=mod_id,
        title=clean_topic,
        category="Custom DSA",
        difficulty="Adaptive",
        viz_type="timeline_trace",
        complexity="Analyzed per prompt",
        preview_snippet=clean_q[:72] + ("..." if len(clean_q) > 72 else ""),
        learning_objective=(
            f"Explain the algorithm, state transitions, invariants, and time/space complexity for: {clean_q}"
        ),
        sections=[
            ConceptSection(
                section_id="problem_statement",
                title="Custom DSA Problem",
                source_page="Learner Prompt",
                content=clean_q,
                tags=["custom", "dsa", clean_topic.lower()],
            ),
            ConceptSection(
                section_id="reasoning_framework",
                title="DSA Reasoning Checklist",
                source_page="Platform Framework",
                content=(
                    "A complete DSA explanation identifies: (1) core data structure/pattern and why it fits, "
                    "(2) initialization and invariant, (3) step-by-step state transitions on a concrete example, "
                    "(4) termination/edge cases, and (5) time & auxiliary space complexity."
                ),
                tags=["invariant", "complexity", "trace", "edge cases"],
            ),
        ],
        core_rules=[
            "State your chosen data structure or algorithmic pattern and why it applies.",
            "Define initialization and invariants before tracing transitions.",
            "Trace concrete intermediate states through termination.",
            "Include time and space complexity plus key edge cases.",
        ],
        important_points=[
            "Avoid jumping straight to code or final answers without explaining state transitions.",
            "Check boundary and empty/single-element edge cases.",
        ],
        practice_problem=PracticeProblem(
            prompt=clean_q,
            requirements=[
                "Chosen data structure / algorithmic strategy and why it works.",
                "Initialization and step-by-step state transitions.",
                "Termination condition, edge cases, and time/space complexity.",
            ],
            input_data={"custom_question": clean_q, "topic": clean_topic},
            expected_final_result={"status": "reasoned_explanation"},
            reference_steps=viz_steps,
            reference_explanation=(
                f"To solve '{clean_q}':\n"
                "1. Identify the core DSA pattern and invariant that eliminates redundant work.\n"
                "2. Initialize pointers/containers cleanly and trace intermediate state updates step by step.\n"
                "3. Verify termination and edge cases (empty input, duplicates/cycles, boundary values), "
                "then state exact time and auxiliary space complexity."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(
                checkpoint_id="strategy",
                title="Algorithm & Data Structure Choice",
                description="Selects the right DSA pattern and explains why it applies.",
            ),
            EvaluationCheckpoint(
                checkpoint_id="state_transitions",
                title="Step-by-Step State Transitions",
                description="Traces concrete steps and invariants accurately.",
            ),
            EvaluationCheckpoint(
                checkpoint_id="complexity_and_edges",
                title="Complexity & Edge Cases",
                description="States termination condition, edge cases, and Big-O time/space.",
            ),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="brute_force_only",
                title="Suboptimal Brute-Force Only",
                description="Proposes brute force without identifying the structural invariant.",
                remediation_focus="exploiting the problem's structure to avoid redundant work",
                recommendation_text="Practise identifying the invariant that reduces brute-force work.",
            ),
            MisconceptionRule(
                code="missing_state_trace",
                title="Missing Intermediate State Trace",
                description="Names the algorithm without explaining how variables/structures change step by step.",
                remediation_focus="walking through a concrete example step by step",
                recommendation_text="Practise dry-running your chosen algorithm on a 4-6 element example.",
            ),
            MisconceptionRule(
                code="missing_complexity_or_edge",
                title="Missing Complexity or Edge Cases",
                description="Leaves out time/space complexity or termination edge cases.",
                remediation_focus="analyzing worst-case Big-O complexity and boundary inputs",
                recommendation_text="Practise checking empty, single-element, and worst-case inputs plus Big-O analysis.",
            ),
        ],
        hint_templates=[
            HintTemplate(
                level=1,
                pedagogical_goal="Teach Step 1: identify the core DSA pattern/invariant and walk through the initial setup.",
                guidance="Teach Step 1 like a course instructor: name the key data structure/pattern for this problem, explain why it avoids brute force, and walk through the initialization step on a concrete small example. Then invite the student to try the main transition.",
            ),
            HintTemplate(
                level=2,
                pedagogical_goal="Teach Step 2: demonstrate one key state transition and ask the student to finish termination and Big-O complexity.",
                guidance="Teach Step 2: show one concrete loop/recursive transition on the example, then ask the student to complete the termination condition, edge cases, and time/space complexity.",
            ),
        ],
        course_steps=[
            (
                f"Lesson Step 1 — Choosing the Pattern & Setup for {clean_topic}:\n"
                "Every strong DSA solution starts by identifying the structural invariant (e.g., sorted order, sliding range, "
                "LIFO/FIFO ordering, or overlapping subproblems) and initializing pointers or containers cleanly.\n"
                f"For '{clean_q}': start by writing down a small 4–5 element input and setting up your initial state.\n\n"
                "Your turn: Which data structure or pointer setup will you initialize, and what is your first transition?"
            ),
            (
                f"Lesson Step 2 — Tracing the State Transitions for {clean_topic}:\n"
                "At each step, update your state variables deliberately while preserving the invariant until the termination condition fires.\n\n"
                "Final check: Walk through the remaining updates to termination, name at least one edge case (empty or single item), "
                "and state the Big-O time and space complexity."
            ),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="custom_edge_analysis",
                title="Space Optimization & Adversarial Inputs",
                description="Test worst-case inputs and consider space optimization.",
                recommendation_text="Next, try testing your approach on adversarial edge cases and check if auxiliary space can be reduced.",
            )
        ],
        starter_code={
            "python": (
                f"# Workspace for: {clean_topic}\n"
                "def solve(data):\n"
                "    # Implement your solution here\n"
                "    return data\n\n"
                "print(solve([1, 2, 3, 4]))\n"
            ),
            "javascript": (
                f"// Workspace for: {clean_topic}\n"
                "function solve(data) {\n"
                "  return data;\n"
                "}\n"
                "console.log(solve([1, 2, 3, 4]));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    vector<int> data = {1, 2, 3, 4};\n"
                "    for (int x : data) cout << x << \" \";\n"
                "    cout << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "import java.util.Arrays;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] data = {1, 2, 3, 4};\n"
                "        System.out.println(Arrays.toString(data));\n"
                "    }\n"
                "}\n"
            ),
        },
    )

    class _CustomModule(LearningModule):
        @property
        def module_id(self) -> str:
            return mod_id

        def get_concept_card(self) -> ConceptCard:
            return card

        def verify_claims(self, claimed_facts: dict[str, Any]) -> dict[str, Any]:
            return {
                "verified": False,
                "extracted_claims": claimed_facts,
                "mismatches": [],
                "confirmed_points": [],
                "missing_trace_elements": [
                    "deterministic claim verification not available for custom questions"
                ],
            }

        def build_reference_trace(self) -> list[dict[str, Any]]:
            return list(viz_steps)

        def get_public_problem_payload(self) -> dict[str, Any]:
            return {
                "module_id": self.module_id,
                "title": card.title,
                "category": card.category,
                "difficulty": card.difficulty,
                "viz_type": card.viz_type,
                "learning_objective": card.learning_objective,
                "prompt": card.practice_problem.prompt,
                "requirements": list(card.practice_problem.requirements),
                "input_data": dict(card.practice_problem.input_data),
                "array": [],
                "target": None,
                "core_rules": list(card.core_rules),
                "important_points": list(card.important_points),
                "starter_code": dict(card.starter_code),
            }

    return _CustomModule()
