"""Tests for the deterministic Tutoring Policy Engine state machine."""

import pytest

from app.contracts.assessment import AssessmentClassification
from app.contracts.session import RunStatus, SessionState
from app.contracts.tutor import TutorAction, UnderstandingLevel
from app.policy.engine import RunAlreadyCompletedError, TutoringPolicyEngine


def _make_session(**kwargs) -> SessionState:
    return SessionState(session_id="s1", module_id="binary_search", **kwargs)


def test_turn_1_correct_gives_demonstrated_understanding():
    engine = TutoringPolicyEngine()
    decision = engine.decide(_make_session(), AssessmentClassification.CORRECT)
    assert decision.action == TutorAction.COMPLETE_SUMMARY
    assert decision.run_completed is True
    assert decision.solution_revealed is False
    assert decision.understanding_level == UnderstandingLevel.DEMONSTRATED_UNDERSTANDING


def test_clarification_does_not_lower_understanding_and_caps_hints_to_1():
    engine = TutoringPolicyEngine()
    s0 = _make_session()
    d1 = engine.decide(s0, AssessmentClassification.CLARIFICATION_NEEDED)
    assert d1.action == TutorAction.ASK_CLARIFICATION
    assert d1.next_clarification_used is True
    assert d1.next_hints_used == 0
    assert d1.run_completed is False

    # Correct on Turn 2 after clarification -> Demonstrated Understanding (no hint given!)
    s1 = _make_session(turns_used=1, clarification_used=True, hints_used=0)
    d2_ok = engine.decide(s1, AssessmentClassification.CORRECT)
    assert d2_ok.understanding_level == UnderstandingLevel.DEMONSTRATED_UNDERSTANDING

    # Wrong on Turn 2 after clarification -> Hint 1 only; Turn 3 wrong -> reveal solution
    d2_bad = engine.decide(s1, AssessmentClassification.PARTIALLY_CORRECT)
    assert d2_bad.action == TutorAction.GIVE_HINT
    assert d2_bad.hint_number == 1
    assert d2_bad.next_hints_used == 1

    s2 = _make_session(turns_used=2, clarification_used=True, hints_used=1)
    d3_bad = engine.decide(s2, AssessmentClassification.INCORRECT)
    assert d3_bad.action == TutorAction.REVEAL_SOLUTION
    assert d3_bad.next_hints_used == 1  # Only Hint 1 given in the entire run!
    assert d3_bad.understanding_level == UnderstandingLevel.GETTING_STARTED
    assert d3_bad.run_completed is True


def test_partial_answer_follows_incorrect_flow_and_progressive_hints():
    engine = TutoringPolicyEngine()
    d1 = engine.decide(_make_session(), AssessmentClassification.PARTIALLY_CORRECT)
    assert d1.action == TutorAction.GIVE_HINT
    assert d1.hint_number == 1

    d2 = engine.decide(_make_session(turns_used=1, hints_used=1), AssessmentClassification.PARTIALLY_CORRECT)
    assert d2.action == TutorAction.GIVE_HINT
    assert d2.hint_number == 2

    d3_ok = engine.decide(_make_session(turns_used=2, hints_used=2), AssessmentClassification.CORRECT)
    assert d3_ok.action == TutorAction.COMPLETE_SUMMARY
    assert d3_ok.understanding_level == UnderstandingLevel.DEVELOPING

    d3_fail = engine.decide(_make_session(turns_used=2, hints_used=2), AssessmentClassification.INCORRECT)
    assert d3_fail.action == TutorAction.REVEAL_SOLUTION
    assert d3_fail.understanding_level == UnderstandingLevel.GETTING_STARTED


def test_empty_offtopic_injection_consume_turn_without_hint():
    engine = TutoringPolicyEngine()
    for cls in (
        AssessmentClassification.EMPTY,
        AssessmentClassification.OFF_TOPIC,
        AssessmentClassification.PROMPT_INJECTION,
    ):
        d = engine.decide(_make_session(turns_used=0), cls)
        assert d.action == TutorAction.REDIRECT
        assert d.next_turn_number == 1
        assert d.next_hints_used == 0
        assert d.run_completed is False

        # On Turn 3, non-correct ends run with solution reveal
        d3 = engine.decide(_make_session(turns_used=2, hints_used=1), cls)
        assert d3.action == TutorAction.REVEAL_SOLUTION
        assert d3.run_completed is True
        assert d3.understanding_level == UnderstandingLevel.GETTING_STARTED


def test_show_solution_ends_run_immediately_and_blocks_fourth_turn():
    engine = TutoringPolicyEngine()
    d = engine.decide(_make_session(turns_used=0), AssessmentClassification.SHOW_SOLUTION)
    assert d.action == TutorAction.REVEAL_SOLUTION
    assert d.solution_revealed is True
    assert d.run_completed is True
    assert d.understanding_level == UnderstandingLevel.GETTING_STARTED

    with pytest.raises(RunAlreadyCompletedError):
        engine.decide(_make_session(turns_used=3, run_status=RunStatus.ACTIVE), AssessmentClassification.CORRECT)

    with pytest.raises(RunAlreadyCompletedError):
        engine.decide(_make_session(turns_used=1, run_status=RunStatus.COMPLETED), AssessmentClassification.CORRECT)
