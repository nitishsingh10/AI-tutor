"""Tests for full DSA catalog, custom DSA questions, and multi-DSA visualization specs."""

from fastapi.testclient import TestClient

from app.contracts.tutor import TutorAction, UnderstandingLevel
from app.engines.assessment import LLMAssessmentPayload
from app.main import create_app
from tests.conftest import ScriptedMockProvider, default_tutor_fn


def _client() -> TestClient:
    def assess_fn(_sys: str, user_prompt: str) -> LLMAssessmentPayload:
        if "complete" in user_prompt.lower():
            return LLMAssessmentPayload(
                classification="correct",
                completeness_score=1.0,
                conceptual_understanding_score=1.0,
                confidence=0.95,
                demonstrated_strengths=["Accurate explanation of state transitions"],
            )
        return LLMAssessmentPayload(
            classification="partially_correct",
            completeness_score=0.4,
            conceptual_understanding_score=0.5,
            confidence=0.9,
            missing_elements=["intermediate transitions"],
        )

    return TestClient(
        create_app(
            provider=ScriptedMockProvider(assess_fn=assess_fn, tutor_fn=default_tutor_fn)
        )
    )


def test_modules_catalog_includes_all_core_dsa_categories():
    client = _client()
    res = client.get("/api/modules")
    assert res.status_code == 200
    data = res.json()
    assert data["default_module"] == "binary_search"
    ids = {m["module_id"] for m in data["modules"]}
    assert {
        "binary_search",
        "two_pointers",
        "sliding_window",
        "bubble_sort",
        "valid_parentheses",
        "linked_list_reversal",
        "tree_dfs",
        "graph_bfs",
        "dp_climbing_stairs",
    }.issubset(ids)


def test_every_curated_dsa_module_supports_session_reveal_and_full_animation_trace():
    client = _client()
    modules = client.get("/api/modules").json()["modules"]
    for mod in modules:
        mid = mod["module_id"]
        created = client.post("/api/sessions", json={"module_id": mid})
        assert created.status_code == 201
        s = created.json()
        assert s["module_id"] == mid
        assert s["visualization"]["viz_type"] == mod["viz_type"]
        assert s["visualization"]["is_spoiler_free"] is True

        revealed = client.post(
            f"/api/sessions/{s['session_id']}/interact",
            json={"message": "", "action": "show_solution"},
        ).json()
        assert revealed["action"] == TutorAction.REVEAL_SOLUTION.value
        assert revealed["understanding_level"] == UnderstandingLevel.GETTING_STARTED.value
        assert revealed["visualization"]["mode"] == "full_solution_trace"
        assert len(revealed["visualization"]["steps"]) >= 2


def test_custom_dsa_question_works_end_to_end():
    client = _client()
    created = client.post(
        "/api/sessions",
        json={
            "custom_topic": "Kadane's Algorithm",
            "custom_question": "Explain how Kadane's algorithm finds maximum subarray sum on [-2, 1, -3, 4, -1, 2, 1].",
        },
    )
    assert created.status_code == 201
    s = created.json()
    assert s["module_id"].startswith("custom_")
    assert s["visualization"]["viz_type"] == "timeline_trace"

    t1 = client.post(
        f"/api/sessions/{s['session_id']}/interact",
        json={"message": "We track a running sum and reset if negative."},
    ).json()
    assert t1["action"] == TutorAction.GIVE_HINT.value
    assert t1["hints_used"] == 1

    t2 = client.post(
        f"/api/sessions/{s['session_id']}/interact",
        json={"message": "complete answer explaining curr_max and global_max"},
    ).json()
    assert t2["action"] == TutorAction.COMPLETE_SUMMARY.value
    assert t2["understanding_level"] == UnderstandingLevel.DEVELOPING.value
    assert t2["visualization"]["mode"] == "full_solution_trace"


def test_i_dont_know_triggers_step_by_step_course_teaching():
    from app.providers.base import ProviderTimeoutError

    client = TestClient(
        create_app(provider=ScriptedMockProvider(error_to_raise=ProviderTimeoutError("offline", retryable=False)))
    )
    sid = client.post("/api/sessions", json={"module_id": "binary_search"}).json()["session_id"]

    # Turn 1: Student says "I don't know" -> Tutor explicitly teaches Step 1!
    t1 = client.post(f"/api/sessions/{sid}/interact", json={"message": "I don't know"}).json()
    assert t1["action"] == TutorAction.GIVE_HINT.value
    assert t1["hint_number"] == 1
    assert "Lesson Step 1" in t1["tutor_message"]
    assert "mid = floor((0 + 8) / 2) = 4" in t1["tutor_message"]

    # Turn 2: Student still doesn't know -> Tutor explicitly teaches Step 2!
    t2 = client.post(f"/api/sessions/{sid}/interact", json={"message": "I still don't know"}).json()
    assert t2["action"] == TutorAction.GIVE_HINT.value
    assert t2["hint_number"] == 2
    assert "Lesson Step 2" in t2["tutor_message"]
    assert "mid = floor((5 + 8) / 2) = 6" in t2["tutor_message"]

    # Turn 3: Student asks again -> Complete solution revealed + summary
    t3 = client.post(f"/api/sessions/{sid}/interact", json={"message": "teach me the rest"}).json()
    assert t3["action"] == TutorAction.REVEAL_SOLUTION.value
    assert t3["run_status"] == "completed"
    assert t3["understanding_level"] == UnderstandingLevel.GETTING_STARTED.value
    assert t3["worked_solution"] is not None

