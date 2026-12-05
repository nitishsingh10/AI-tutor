"""Deterministic Binary Search execution simulator and objective claim verifier."""

from __future__ import annotations

from typing import Any

from app.contracts.assessment import DeterministicVerification
from app.contracts.visualization import ArrayElementState, BinarySearchVizState


def simulate_binary_search(array: list[int], target: int) -> dict[str, Any]:
    """Run iterative Binary Search using mid = floor((low + high) / 2)."""
    n = len(array)
    if n == 0:
        return {
            "array": [],
            "target": target,
            "steps": [],
            "found": False,
            "final_index": -1,
            "inspected_count": 0,
            "mid_sequence": [],
        }

    low = 0
    high = n - 1
    steps: list[dict[str, Any]] = []
    mid_sequence: list[int] = []
    inspected_count = 0
    found = False
    final_index = -1
    iteration = 0

    while low <= high:
        iteration += 1
        mid = (low + high) // 2
        mid_val = array[mid]
        inspected_count += 1
        mid_sequence.append(mid)

        element_states = [
            ArrayElementState.ACTIVE if low <= idx <= high else ArrayElementState.DISCARDED
            for idx in range(n)
        ]

        next_low = low
        next_high = high
        if mid_val == target:
            comparison = f"array[{mid}] == {target}"
            decision = "Target found"
            found = True
            final_index = mid
            element_states[mid] = ArrayElementState.FOUND
        elif mid_val < target:
            comparison = f"array[{mid}] ({mid_val}) < {target}"
            next_low = mid + 1
            decision = f"{target} is greater. Set low = {next_low}"
            element_states[mid] = ArrayElementState.MID
        else:
            comparison = f"array[{mid}] ({mid_val}) > {target}"
            next_high = mid - 1
            decision = f"{target} is smaller. Set high = {next_high}"
            element_states[mid] = ArrayElementState.MID

        viz_state = BinarySearchVizState(
            iteration=iteration,
            low=low,
            high=high,
            mid=mid,
            mid_value=mid_val,
            target=target,
            comparison=comparison,
            decision=decision,
            next_low=next_low,
            next_high=next_high,
            found=found,
            inspected_count=inspected_count,
            element_states=element_states,
        )
        steps.append(viz_state.model_dump())

        if found:
            break
        low = next_low
        high = next_high

    return {
        "array": list(array),
        "target": target,
        "steps": steps,
        "found": found,
        "final_index": final_index,
        "inspected_count": inspected_count,
        "mid_sequence": mid_sequence,
    }


def verify_binary_search_claims(
    array: list[int],
    target: int,
    claimed: dict[str, Any],
) -> DeterministicVerification:
    """Verify objective learner trace claims against the deterministic simulator."""
    sim = simulate_binary_search(array, target)
    expected_steps = sim["steps"]
    expected_mids = sim["mid_sequence"]
    expected_index = sim["final_index"]
    expected_count = sim["inspected_count"]

    mismatches: list[str] = []
    confirmed: list[str] = []
    missing: list[str] = []

    if not claimed:
        return DeterministicVerification(
            verified=False,
            extracted_claims={},
            mismatches=[],
            confirmed_points=[],
            missing_trace_elements=[
                "initial low and high",
                "mid sequence",
                "boundary updates",
                "final index",
                "middle elements inspected count",
            ],
        )

    init_low = claimed.get("initial_low")
    init_high = claimed.get("initial_high")
    if init_low is not None and init_high is not None:
        if init_low == 0 and init_high == len(array) - 1:
            confirmed.append(f"Initial bounds low=0, high={len(array) - 1} are accurate.")
        else:
            mismatches.append(
                f"Initial bounds should be low=0, high={len(array) - 1}, "
                f"not low={init_low}, high={init_high}."
            )
    else:
        missing.append("initial low and high")

    claimed_mids = claimed.get("mid_sequence")
    if isinstance(claimed_mids, list) and len(claimed_mids) > 0:
        if claimed_mids == expected_mids:
            confirmed.append(f"Mid sequence {expected_mids} is accurate.")
        else:
            mismatches.append(
                f"Mid sequence {claimed_mids} does not match expected trace {expected_mids}."
            )
    else:
        missing.append("complete mid index sequence")

    claimed_values = claimed.get("mid_values")
    expected_values = [s["mid_value"] for s in expected_steps]
    if isinstance(claimed_values, list) and len(claimed_values) > 0:
        if claimed_values == expected_values:
            confirmed.append(f"Inspected array values {expected_values} are accurate.")
        else:
            mismatches.append(
                f"Inspected array values {claimed_values} do not match {expected_values}."
            )

    claimed_updates = claimed.get("boundary_updates")
    expected_updates = [
        {"low": s["next_low"], "high": s["next_high"]}
        for s in expected_steps
        if not s["found"]
    ]
    if isinstance(claimed_updates, list) and len(claimed_updates) > 0:
        # Accept either explicit next_low/next_high pairs or partial mentions verified step-by-step
        ok_updates = len(claimed_updates) == len(expected_updates)
        if ok_updates:
            for cu, eu in zip(claimed_updates, expected_updates):
                if not isinstance(cu, dict):
                    ok_updates = False
                    break
                c_low = cu.get("low")
                c_high = cu.get("high")
                if c_low is not None and c_low != eu["low"]:
                    ok_updates = False
                    break
                if c_high is not None and c_high != eu["high"]:
                    ok_updates = False
                    break
                if c_low is None and c_high is None:
                    ok_updates = False
                    break
        if ok_updates:
            confirmed.append("Boundary updates (low/high transitions) are accurate.")
        else:
            mismatches.append(
                "Boundary updates are incomplete or incorrect compared to "
                "low=5 (after mid=4) and high=5 (after mid=6)."
            )
    else:
        missing.append("how low and high update after each comparison")

    claimed_final_idx = claimed.get("final_index")
    if claimed_final_idx is not None:
        if claimed_final_idx == expected_index:
            confirmed.append(f"Final target index {expected_index} is accurate.")
        else:
            mismatches.append(
                f"Final index {claimed_final_idx} is incorrect (expected {expected_index})."
            )
    else:
        missing.append("final target index")

    claimed_count = claimed.get("inspected_count")
    if claimed_count is not None:
        if claimed_count == expected_count:
            confirmed.append(f"Inspected count ({expected_count}) is accurate.")
        else:
            mismatches.append(
                f"Inspected element count {claimed_count} is incorrect (expected {expected_count})."
            )
    else:
        missing.append("number of middle elements inspected")

    is_verified = len(mismatches) == 0 and len(missing) == 0
    return DeterministicVerification(
        verified=is_verified,
        extracted_claims=claimed,
        mismatches=mismatches,
        confirmed_points=confirmed,
        missing_trace_elements=missing,
    )
