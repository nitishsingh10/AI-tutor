"""Policy-safe Visualization Planner syncing deterministic traces for any DSA module."""

from __future__ import annotations

from app.contracts.module import LearningModule
from app.contracts.tutor import PolicyDecision
from app.contracts.visualization import (
    ArrayElementState,
    BinarySearchVizState,
    VisualizationMode,
    VisualizationSpec,
    VisualizationStep,
)
from app.modules.binary_search.module import (
    BINARY_SEARCH_ARRAY,
    BINARY_SEARCH_TARGET,
    BinarySearchModule,
)
from app.modules.binary_search.simulator import simulate_binary_search


class VisualizationPlanner:
    """Produces typed, spoiler-safe VisualizationSpecs for every DSA viz_type."""

    def build_initial_spec(self, module: LearningModule | None = None) -> VisualizationSpec:
        """Non-revealing initial workspace view safe from Turn 0."""
        if module is None or module.module_id == "binary_search":
            return self._build_binary_search_initial()

        card = module.get_concept_card()
        input_data = card.practice_problem.input_data
        arr = list(input_data.get("array", input_data.get("nodes", [])))
        target = input_data.get("target")

        initial_state: dict = {
            "iteration": 0,
            "input_data": input_data,
            "decision": f"Explore the problem and explain your step-by-step trace for {card.title}.",
        }
        if card.viz_type == "sorting":
            initial_state["values"] = list(arr)
            initial_state["comparing"] = []
            initial_state["sorted_from"] = len(arr)
        elif card.viz_type == "stack":
            expr = input_data.get("expression", "")
            initial_state.update({"expression": expr, "char_index": -1, "stack": [], "action": "init"})
        elif card.viz_type == "linked_list":
            nodes = list(input_data.get("nodes", []))
            initial_state.update({
                "nodes": nodes,
                "next_ptrs": [i + 1 if i + 1 < len(nodes) else -1 for i in range(len(nodes))],
                "prev_idx": -1,
                "curr_idx": 0 if nodes else -1,
                "next_idx": -1,
            })
        elif card.viz_type in ("graph_bfs", "tree_dfs"):
            initial_state.update({
                "nodes": input_data.get("nodes", []),
                "edges": input_data.get("edges", []),
                "current": None,
                "queue": [],
                "stack": [],
                "visited": [],
            })
        elif card.viz_type == "dp_table":
            n = int(input_data.get("n", 5))
            initial_state.update({"n": n, "dp": [None] * (n + 1), "active_index": None, "dependencies": []})
        elif card.viz_type == "array_pointers":
            initial_state["element_states"] = ["active"] * len(arr)

        return VisualizationSpec(
            viz_type=card.viz_type,
            mode=VisualizationMode.PRACTICE_OVERVIEW,
            title=f"{card.title} Workspace",
            array=arr,
            target=target,
            metadata=dict(input_data),
            steps=[
                VisualizationStep(
                    step_index=0,
                    title="Practice Problem",
                    narration="Spoiler-free view. Submit your explanation to receive feedback or hints.",
                    state=initial_state,
                )
            ],
            active_step_index=0,
            is_spoiler_free=True,
            counts_as_hint=False,
        )

    def plan_for_decision(
        self,
        decision: PolicyDecision | None,
        module: LearningModule | None = None,
    ) -> VisualizationSpec:
        """Build visualization strictly obeying solution-reveal and hint-limit policies."""
        if decision is None:
            return self.build_initial_spec(module)

        if module is None or module.module_id == "binary_search":
            return self._plan_binary_search(decision)

        card = module.get_concept_card()
        ref_steps = module.build_reference_trace()
        input_data = card.practice_problem.input_data
        arr = list(input_data.get("array", input_data.get("nodes", [])))
        target = input_data.get("target")

        if decision.allow_full_visualization:
            viz_steps = [
                VisualizationStep(
                    step_index=idx,
                    title=step.get("phase") or f"Step {step.get('iteration', idx + 1)}",
                    narration=step.get("decision") or step.get("comparison") or step.get("state_summary", ""),
                    state=step,
                )
                for idx, step in enumerate(ref_steps)
            ]
            return VisualizationSpec(
                viz_type=card.viz_type,
                mode=VisualizationMode.FULL_SOLUTION_TRACE,
                title=f"{card.title} — Full Execution Trace",
                array=arr,
                target=target,
                metadata=dict(input_data),
                steps=viz_steps,
                active_step_index=0,
                is_spoiler_free=False,
                counts_as_hint=False,
            )

        if decision.allow_guided_visualization:
            # Show non-spoiling guided focus (initial state on Hint 1, first step only on Hint 2)
            if decision.hint_number == 1 or not ref_steps:
                base = self.build_initial_spec(module)
                base.mode = VisualizationMode.GUIDED_STEP_FOCUS
                base.title = f"{card.title} — Guided Focus (Hint 1)"
                base.is_spoiler_free = False
                base.counts_as_hint = True
                if base.steps:
                    base.steps[0].title = "Guided Focus (Hint 1)"
                    base.steps[0].narration = card.hint_templates[0].guidance if card.hint_templates else base.steps[0].narration
                return base

            first = dict(ref_steps[0])
            first["decision"] = (
                card.hint_templates[1].guidance
                if len(card.hint_templates) > 1
                else "Use this first transition to trace the remaining steps."
            )
            return VisualizationSpec(
                viz_type=card.viz_type,
                mode=VisualizationMode.GUIDED_STEP_FOCUS,
                title=f"{card.title} — Guided Focus (Hint 2)",
                array=arr,
                target=target,
                metadata=dict(input_data),
                steps=[
                    VisualizationStep(
                        step_index=0,
                        title="First Step Focus (Hint 2)",
                        narration=first["decision"],
                        state=first,
                    )
                ],
                active_step_index=0,
                is_spoiler_free=False,
                counts_as_hint=True,
            )

        return self.build_initial_spec(module)

    def _build_binary_search_initial(self) -> VisualizationSpec:
        n = len(BINARY_SEARCH_ARRAY)
        initial_state = BinarySearchVizState(
            iteration=0,
            low=None,
            high=None,
            mid=None,
            mid_value=None,
            target=BINARY_SEARCH_TARGET,
            comparison="Awaiting your explanation",
            decision="Inspect the sorted array and trace how Binary Search locates 31.",
            found=False,
            inspected_count=0,
            element_states=[ArrayElementState.ACTIVE] * n,
        )
        return VisualizationSpec(
            viz_type="binary_search",
            mode=VisualizationMode.PRACTICE_OVERVIEW,
            title="Binary Search Workspace",
            array=list(BINARY_SEARCH_ARRAY),
            target=BINARY_SEARCH_TARGET,
            steps=[
                VisualizationStep(
                    step_index=0,
                    title="Practice Problem",
                    narration="Sorted array of 9 elements (indices 0 to 8). Target: 31.",
                    state=initial_state.model_dump(),
                )
            ],
            active_step_index=0,
            is_spoiler_free=True,
            counts_as_hint=False,
        )

    def _plan_binary_search(self, decision: PolicyDecision) -> VisualizationSpec:
        sim = simulate_binary_search(BINARY_SEARCH_ARRAY, BINARY_SEARCH_TARGET)
        sim_steps = sim["steps"]

        if decision.allow_full_visualization:
            viz_steps = [
                VisualizationStep(
                    step_index=idx,
                    title=f"Iteration {step['iteration']}",
                    narration=f"{step['comparison']} -> {step['decision']}",
                    state=step,
                )
                for idx, step in enumerate(sim_steps)
            ]
            return VisualizationSpec(
                viz_type="binary_search",
                mode=VisualizationMode.FULL_SOLUTION_TRACE,
                title="Complete Binary Search Execution Trace",
                array=list(BINARY_SEARCH_ARRAY),
                target=BINARY_SEARCH_TARGET,
                steps=viz_steps,
                active_step_index=0,
                is_spoiler_free=False,
                counts_as_hint=False,
            )

        if decision.allow_guided_visualization:
            if decision.hint_number == 1:
                hint1_state = BinarySearchVizState(
                    iteration=1,
                    low=0,
                    high=len(BINARY_SEARCH_ARRAY) - 1,
                    mid=None,
                    mid_value=None,
                    target=BINARY_SEARCH_TARGET,
                    comparison="Compute mid = floor((low + high) / 2)",
                    decision="Bounds initialized: low = 0, high = 8. Calculate the first middle index.",
                    found=False,
                    inspected_count=0,
                    element_states=[ArrayElementState.ACTIVE] * len(BINARY_SEARCH_ARRAY),
                )
                return VisualizationSpec(
                    viz_type="binary_search",
                    mode=VisualizationMode.GUIDED_STEP_FOCUS,
                    title="Guided Focus — Hint 1",
                    array=list(BINARY_SEARCH_ARRAY),
                    target=BINARY_SEARCH_TARGET,
                    steps=[
                        VisualizationStep(
                            step_index=0,
                            title="Initial Bounds (Hint 1)",
                            narration="low = 0, high = 8. Calculate the first middle index and compare array[mid] with 31.",
                            state=hint1_state.model_dump(),
                        )
                    ],
                    active_step_index=0,
                    is_spoiler_free=False,
                    counts_as_hint=True,
                )

            first_step = dict(sim_steps[0])
            first_step["decision"] = "31 > 23 — How do low and high update next?"
            return VisualizationSpec(
                viz_type="binary_search",
                mode=VisualizationMode.GUIDED_STEP_FOCUS,
                title="Guided Focus — Hint 2",
                array=list(BINARY_SEARCH_ARRAY),
                target=BINARY_SEARCH_TARGET,
                steps=[
                    VisualizationStep(
                        step_index=0,
                        title="First Comparison (Hint 2)",
                        narration="At mid = 4, array[4] = 23 < 31. Update low/high and trace the remaining iterations.",
                        state=first_step,
                    )
                ],
                active_step_index=0,
                is_spoiler_free=False,
                counts_as_hint=True,
            )

        return self._build_binary_search_initial()


# Ensure BinarySearchModule passes cleanly if referenced
_ = BinarySearchModule
