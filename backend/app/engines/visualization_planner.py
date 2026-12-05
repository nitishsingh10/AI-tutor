"""Policy-safe Visualization Planner syncing deterministic traces with tutoring limits."""

from __future__ import annotations

from app.contracts.tutor import PolicyDecision
from app.contracts.visualization import (
    ArrayElementState,
    BinarySearchVizState,
    VisualizationMode,
    VisualizationSpec,
    VisualizationStep,
)
from app.modules.binary_search.module import BINARY_SEARCH_ARRAY, BINARY_SEARCH_TARGET
from app.modules.binary_search.simulator import simulate_binary_search


class VisualizationPlanner:
    """Produces typed, spoiler-safe VisualizationSpecs governed by PolicyDecision."""

    def build_initial_spec(self) -> VisualizationSpec:
        """Non-revealing practice array view visible from the start of a run."""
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

    def plan_for_decision(self, decision: PolicyDecision | None) -> VisualizationSpec:
        """Build visualization strictly obeying solution-reveal and hint-limit policies."""
        if decision is None:
            return self.build_initial_spec()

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
                # Hint 1 visual: highlight initial search range [0..8] without spoiling mid=4 or index 5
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

            # Hint 2 visual: show Iteration 1 comparison (mid=4, val=23 < 31) without revealing mid=6 or index=5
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

        return self.build_initial_spec()
