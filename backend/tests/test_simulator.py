"""Tests for deterministic Binary Search simulator and objective claim verification."""

from app.modules.binary_search.module import (
    BINARY_SEARCH_ARRAY,
    BINARY_SEARCH_TARGET,
    BinarySearchModule,
)
from app.modules.binary_search.simulator import (
    simulate_binary_search,
    verify_binary_search_claims,
)


def test_competition_reference_trace():
    sim = simulate_binary_search(BINARY_SEARCH_ARRAY, BINARY_SEARCH_TARGET)
    assert sim["found"] is True
    assert sim["final_index"] == 5
    assert sim["inspected_count"] == 3
    assert sim["mid_sequence"] == [4, 6, 5]

    steps = sim["steps"]
    assert len(steps) == 3

    assert steps[0]["low"] == 0 and steps[0]["high"] == 8 and steps[0]["mid"] == 4
    assert steps[0]["mid_value"] == 23 and steps[0]["next_low"] == 5 and steps[0]["next_high"] == 8

    assert steps[1]["low"] == 5 and steps[1]["high"] == 8 and steps[1]["mid"] == 6
    assert steps[1]["mid_value"] == 38 and steps[1]["next_low"] == 5 and steps[1]["next_high"] == 5

    assert steps[2]["low"] == 5 and steps[2]["high"] == 5 and steps[2]["mid"] == 5
    assert steps[2]["mid_value"] == 31 and steps[2]["found"] is True


def test_optional_coding_test_cases_in_simulator():
    card = BinarySearchModule().get_concept_card()
    for case in card.optional_coding_test_cases:
        res = simulate_binary_search(case["array"], case["target"])
        assert res["final_index"] == case["expected"]


def test_claim_verifier_accepts_accurate_trace_and_rejects_mismatches():
    good = verify_binary_search_claims(
        BINARY_SEARCH_ARRAY,
        BINARY_SEARCH_TARGET,
        {
            "initial_low": 0,
            "initial_high": 8,
            "mid_sequence": [4, 6, 5],
            "mid_values": [23, 38, 31],
            "boundary_updates": [{"low": 5}, {"high": 5}],
            "final_index": 5,
            "inspected_count": 3,
        },
    )
    assert good.verified is True
    assert good.mismatches == []

    bad = verify_binary_search_claims(
        BINARY_SEARCH_ARRAY,
        BINARY_SEARCH_TARGET,
        {
            "initial_low": 0,
            "initial_high": 8,
            "mid_sequence": [4, 5],
            "mid_values": [23, 31],
            "boundary_updates": [{"low": 4}],
            "final_index": 5,
            "inspected_count": 2,
        },
    )
    assert bad.verified is False
    assert len(bad.mismatches) >= 3
