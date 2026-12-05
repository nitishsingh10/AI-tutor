"""Tests for policy-safe visualization planning and simulator consistency."""

from app.contracts.tutor import PolicyDecision, TutorAction, UnderstandingLevel
from app.contracts.visualization import VisualizationMode
from app.engines.visualization_planner import VisualizationPlanner
from app.modules.binary_search.simulator import simulate_binary_search


def test_initial_visualization_is_spoiler_free():
    planner = VisualizationPlanner()
    spec = planner.build_initial_spec()
    assert spec.mode == VisualizationMode.PRACTICE_OVERVIEW
    assert spec.is_spoiler_free is True
    assert spec.counts_as_hint is False
    assert spec.target == 31
    assert spec.array == [3, 8, 12, 17, 23, 31, 38, 42, 56]
    assert spec.steps[0].state["mid"] is None


def test_guided_visualization_counts_as_hint_and_never_leaks_final_answer():
    planner = VisualizationPlanner()
    h1 = planner.plan_for_decision(
        PolicyDecision(
            action=TutorAction.GIVE_HINT,
            hint_number=1,
            next_turn_number=1,
            next_hints_used=1,
            next_clarification_used=False,
            run_completed=False,
            solution_revealed=False,
            allow_guided_visualization=True,
            reason_code="hint_1",
        )
    )
    assert h1.mode == VisualizationMode.GUIDED_STEP_FOCUS
    assert h1.counts_as_hint is True
    assert h1.steps[0].state["mid"] is None

    h2 = planner.plan_for_decision(
        PolicyDecision(
            action=TutorAction.GIVE_HINT,
            hint_number=2,
            next_turn_number=2,
            next_hints_used=2,
            next_clarification_used=False,
            run_completed=False,
            solution_revealed=False,
            allow_guided_visualization=True,
            reason_code="hint_2",
        )
    )
    assert h2.mode == VisualizationMode.GUIDED_STEP_FOCUS
    assert h2.counts_as_hint is True
    assert len(h2.steps) == 1
    assert h2.steps[0].state["mid"] == 4
    assert h2.steps[0].state["found"] is False


def test_full_visualization_only_when_permitted_and_matches_simulator():
    planner = VisualizationPlanner()
    sim = simulate_binary_search([3, 8, 12, 17, 23, 31, 38, 42, 56], 31)
    full = planner.plan_for_decision(
        PolicyDecision(
            action=TutorAction.REVEAL_SOLUTION,
            next_turn_number=3,
            next_hints_used=2,
            next_clarification_used=False,
            run_completed=True,
            solution_revealed=True,
            understanding_level=UnderstandingLevel.GETTING_STARTED,
            allow_full_visualization=True,
            reason_code="reveal",
        )
    )
    assert full.mode == VisualizationMode.FULL_SOLUTION_TRACE
    assert len(full.steps) == len(sim["steps"]) == 3
    assert [s.state["mid"] for s in full.steps] == sim["mid_sequence"] == [4, 6, 5]
