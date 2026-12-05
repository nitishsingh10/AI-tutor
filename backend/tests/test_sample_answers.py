"""Tests for the three supplied Concept Card sample learner answers (A, B, C)."""

from fastapi.testclient import TestClient

from app.contracts.assessment import MisconceptionFinding
from app.contracts.tutor import TutorAction, UnderstandingLevel
from app.engines.assessment import ClaimedBoundaryUpdate, ClaimedTrace, LLMAssessmentPayload
from app.main import create_app
from app.modules.binary_search.module import BinarySearchModule
from tests.conftest import ScriptedMockProvider, default_tutor_fn


def _sample_answers():
    return {item["label"]: item["answer"] for item in BinarySearchModule().get_concept_card().sample_answers}


def test_sample_answer_a_fully_correct():
    samples = _sample_answers()

    def assess_fn(_sys: str, _usr: str) -> LLMAssessmentPayload:
        return LLMAssessmentPayload(
            classification="correct",
            completeness_score=1.0,
            conceptual_understanding_score=1.0,
            confidence=0.98,
            claimed_trace=ClaimedTrace(
                initial_low=0,
                initial_high=8,
                mid_sequence=[4, 6, 5],
                mid_values=[23, 38, 31],
                boundary_updates=[
                    ClaimedBoundaryUpdate(low=5),
                    ClaimedBoundaryUpdate(high=5),
                ],
                final_index=5,
                inspected_count=3,
            ),
            demonstrated_strengths=["Complete trace with bounds, mid sequence, and count"],
        )

    client = TestClient(create_app(provider=ScriptedMockProvider(assess_fn=assess_fn, tutor_fn=default_tutor_fn)))
    sid = client.post("/api/sessions").json()["session_id"]
    resp = client.post(f"/api/sessions/{sid}/interact", json={"message": samples["fully_correct"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == TutorAction.COMPLETE_SUMMARY.value
    assert data["run_status"] == "completed"
    assert data["hints_used"] == 0
    assert data["understanding_level"] == UnderstandingLevel.DEMONSTRATED_UNDERSTANDING.value
    assert data["summary"]["next_step_recommendation"]


def test_sample_answer_b_partially_correct_targets_missing_updates():
    samples = _sample_answers()

    def assess_fn(_sys: str, _usr: str) -> LLMAssessmentPayload:
        return LLMAssessmentPayload(
            classification="partially_correct",
            completeness_score=0.45,
            conceptual_understanding_score=0.6,
            confidence=0.92,
            claimed_trace=ClaimedTrace(mid_sequence=[4], mid_values=[23], final_index=5),
            misconceptions=[
                MisconceptionFinding(
                    code="incomplete_trace_omission",
                    title="Incomplete Boundary & Iteration Trace",
                    confidence=0.9,
                    evidence="Mentions first mid=4 (23) and right direction, omits low/high updates and remaining iterations",
                    remediation_focus="how low and high update and tracing remaining iterations",
                )
            ],
            missing_elements=["low and high boundary updates", "remaining iterations (mid 6 and 5)", "inspected count"],
            demonstrated_strengths=["Correctly identified first mid=4, array[4]=23, and moving right"],
        )

    client = TestClient(create_app(provider=ScriptedMockProvider(assess_fn=assess_fn, tutor_fn=default_tutor_fn)))
    sid = client.post("/api/sessions").json()["session_id"]
    resp = client.post(f"/api/sessions/{sid}/interact", json={"message": samples["partially_correct"]})
    data = resp.json()
    assert data["action"] == TutorAction.GIVE_HINT.value
    assert data["hint_number"] == 1
    assert data["run_status"] == "active"
    assert data["hints_used"] == 1


def test_sample_answer_c_sequential_search_misconception():
    samples = _sample_answers()

    def assess_fn(_sys: str, _usr: str) -> LLMAssessmentPayload:
        return LLMAssessmentPayload(
            classification="incorrect",
            completeness_score=0.1,
            conceptual_understanding_score=0.1,
            confidence=0.97,
            misconceptions=[
                MisconceptionFinding(
                    code="linear_scan",
                    title="Sequential / Linear Search Misconception",
                    confidence=0.96,
                    evidence="Checks 3, 8, 12, 17, 23 and 31 one by one",
                    remediation_focus="calculating the middle index first and comparing array[mid] with the target",
                )
            ],
            missing_elements=["middle index calculation", "halving the search range"],
        )

    client = TestClient(create_app(provider=ScriptedMockProvider(assess_fn=assess_fn, tutor_fn=default_tutor_fn)))
    sid = client.post("/api/sessions").json()["session_id"]
    resp = client.post(f"/api/sessions/{sid}/interact", json={"message": samples["sequential_misconception"]})
    data = resp.json()
    assert data["action"] == TutorAction.GIVE_HINT.value
    assert data["hint_number"] == 1
    assert "middle" in data["tutor_message"].lower()
