"""Deterministic searching simulators: Binary Search (reference), Linear Search, Lower/Upper Bound."""

from __future__ import annotations

from typing import Any

from app.contracts.assessment import DeterministicVerification
from app.modules.binary_search.module import BINARY_SEARCH_ARRAY, BINARY_SEARCH_TARGET
from app.modules.binary_search.simulator import (
    simulate_binary_search,
    verify_binary_search_claims,
)
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator
from app.simulators.validators import validate_int, validate_int_list


class BinarySearchSimulator(AlgorithmSimulator):
    """Reference-quality deterministic Binary Search simulator and claim verifier."""

    @property
    def algorithm_id(self) -> str:
        return "binary_search"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("binary_search",)

    @property
    def viz_type(self) -> str:
        return "binary_search"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)",
            time_average="O(log n)",
            time_worst="O(log n)",
            space="O(1)",
            notes="Requires sorted ascending input with O(1) random access.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": list(BINARY_SEARCH_ARRAY), "target": BINARY_SEARCH_TARGET}

    def input_schema_description(self) -> str:
        return '{"array": "sorted ascending list[int] (0..64 items)", "target": "int"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=0, max_len=64, require_sorted=True)
        target = validate_int(raw_input.get("target"), field="target")
        return {"array": arr, "target": target}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        n = len(arr)
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized Binary Search on {n} sorted elements for target {validated_input['target']}.",
            "variables": {"low": 0 if n > 0 else None, "high": n - 1 if n > 0 else None, "mid": None, "target": validated_input["target"], "inspected_count": 0},
            "data_structure_state": {"array": list(arr), "element_states": ["active"] * n},
            "state": {
                "iteration": 0,
                "low": 0 if n > 0 else None,
                "high": n - 1 if n > 0 else None,
                "mid": None,
                "mid_value": None,
                "target": validated_input["target"],
                "found": False,
                "inspected_count": 0,
                "element_states": ["active"] * n,
            },
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        target = validated_input["target"]
        sim = simulate_binary_search(arr, target)
        init = self.initial_state(validated_input)

        frames: list[SimulationStepFrame] = []
        for idx, step in enumerate(sim["steps"], start=1):
            op = "found_target" if step["found"] else ("narrow_right" if step["next_low"] != step["low"] else "narrow_left")
            frames.append(
                SimulationStepFrame(
                    step_index=idx,
                    operation_performed=op,
                    explanation=f"Iteration {step['iteration']}: low={step['low']}, high={step['high']}, mid={step['mid']} (array[{step['mid']}]={step['mid_value']}). {step['comparison']} -> {step['decision']}",
                    variables={
                        "low": step["low"],
                        "high": step["high"],
                        "mid": step["mid"],
                        "mid_value": step["mid_value"],
                        "next_low": step["next_low"],
                        "next_high": step["next_high"],
                        "target": target,
                        "inspected_count": step["inspected_count"],
                        "found": step["found"],
                    },
                    data_structure_state={
                        "array": list(arr),
                        "element_states": list(step["element_states"]),
                    },
                    state=step,
                )
            )
        if not sim["found"]:
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="terminate_not_found",
                    explanation=f"Search interval exhausted (low > high). Target {target} is not present; returning -1.",
                    variables={"final_index": -1, "found": False, "inspected_count": sim["inspected_count"], "target": target},
                    data_structure_state={"array": list(arr), "element_states": ["discarded"] * len(arr)},
                    state={"iteration": len(frames) + 1, "found": False, "final_index": -1, "inspected_count": sim["inspected_count"], "target": target, "element_states": ["discarded"] * len(arr)},
                )
            )
        return init, frames

    def verify_claims(
        self,
        validated_input: dict[str, Any],
        claimed_facts: dict[str, Any],
    ) -> DeterministicVerification:
        return verify_binary_search_claims(
            validated_input["array"],
            validated_input["target"],
            claimed_facts,
        )


class LinearSearchSimulator(AlgorithmSimulator):
    """Deterministic Linear Search simulator."""

    @property
    def algorithm_id(self) -> str:
        return "linear_search"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("linear_search",)

    @property
    def viz_type(self) -> str:
        return "array_pointers"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)",
            time_average="O(n)",
            time_worst="O(n)",
            space="O(1)",
            notes="Works on unsorted arrays and sequential collections.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [7, 2, 14, 9, 5, 11], "target": 9}

    def input_schema_description(self) -> str:
        return '{"array": "list[int] (0..64 items)", "target": "int"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=0, max_len=64)
        target = validate_int(raw_input.get("target"), field="target")
        return {"array": arr, "target": target}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Ready to scan {len(arr)} elements sequentially for target {validated_input['target']}.",
            "variables": {"index": 0 if arr else None, "target": validated_input["target"], "inspected_count": 0},
            "data_structure_state": {"array": list(arr), "element_states": ["active"] * len(arr)},
            "state": {"iteration": 0, "index": None, "target": validated_input["target"], "found": False, "element_states": ["active"] * len(arr)},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        target = validated_input["target"]
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []
        found_idx = -1

        for i, val in enumerate(arr):
            states = ["discarded" if j < i else "active" for j in range(len(arr))]
            matched = val == target
            states[i] = "found" if matched else "pointer"
            decision = f"Match! array[{i}] == {target}. Return index {i}." if matched else f"array[{i}] = {val} != {target}; advance to index {i + 1}."
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="found_target" if matched else "inspect_element",
                    explanation=decision,
                    variables={"index": i, "value": val, "target": target, "found": matched, "inspected_count": i + 1},
                    data_structure_state={"array": list(arr), "element_states": states},
                    state={"iteration": i + 1, "index": i, "value": val, "target": target, "found": matched, "inspected_count": i + 1, "decision": decision, "element_states": states},
                )
            )
            if matched:
                found_idx = i
                break

        if found_idx == -1:
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="terminate_not_found",
                    explanation=f"Scanned all {len(arr)} elements; target {target} not found (-1).",
                    variables={"final_index": -1, "found": False, "inspected_count": len(arr)},
                    data_structure_state={"array": list(arr), "element_states": ["discarded"] * len(arr)},
                    state={"iteration": len(frames) + 1, "found": False, "final_index": -1, "inspected_count": len(arr), "element_states": ["discarded"] * len(arr)},
                )
            )
        return init, frames


class LowerUpperBoundSimulator(AlgorithmSimulator):
    """Deterministic Lower Bound / Upper Bound Binary Search simulator."""

    @property
    def algorithm_id(self) -> str:
        return "lower_upper_bound"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("lower_upper_bound",)

    @property
    def viz_type(self) -> str:
        return "binary_search"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(log n)",
            time_average="O(log n)",
            time_worst="O(log n)",
            space="O(1)",
            notes="Converges to leftmost boundary index even with duplicate keys.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [1, 2, 4, 4, 4, 7, 9], "target": 4, "bound_type": "lower"}

    def input_schema_description(self) -> str:
        return '{"array": "sorted ascending list[int]", "target": "int", "bound_type": "lower | upper"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=0, max_len=64, require_sorted=True)
        target = validate_int(raw_input.get("target"), field="target")
        btype = str(raw_input.get("bound_type", "lower")).lower()
        if btype not in {"lower", "upper"}:
            btype = "lower"
        return {"array": arr, "target": target, "bound_type": btype}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized {validated_input['bound_type']} bound search on {len(arr)} elements for target {validated_input['target']}.",
            "variables": {"low": 0, "high": len(arr), "bound_type": validated_input["bound_type"], "target": validated_input["target"]},
            "data_structure_state": {"array": list(arr), "element_states": ["active"] * len(arr)},
            "state": {"iteration": 0, "low": 0, "high": len(arr), "mid": None, "target": validated_input["target"], "element_states": ["active"] * len(arr)},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        target = validated_input["target"]
        btype = validated_input["bound_type"]
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []
        low, high = 0, len(arr)
        step = 0

        while low < high:
            step += 1
            mid = low + (high - low) // 2
            cond = (arr[mid] >= target) if btype == "lower" else (arr[mid] > target)
            op_sym = ">=" if btype == "lower" else ">"
            next_low, next_high = (low, mid) if cond else (mid + 1, high)
            states = ["active" if low <= i < high else "discarded" for i in range(len(arr))]
            if 0 <= mid < len(arr):
                states[mid] = "mid"
            decision = (
                f"arr[{mid}]={arr[mid]} {op_sym} {target}: keep mid as candidate, set high = {mid}."
                if cond
                else f"arr[{mid}]={arr[mid]} does not satisfy {op_sym} {target}: set low = {mid + 1}."
            )
            frames.append(
                SimulationStepFrame(
                    step_index=step,
                    operation_performed="narrow_left_inclusive" if cond else "narrow_right_exclusive",
                    explanation=decision,
                    variables={"low": low, "high": high, "mid": mid, "mid_value": arr[mid], "next_low": next_low, "next_high": next_high, "bound_type": btype},
                    data_structure_state={"array": list(arr), "element_states": states},
                    state={"iteration": step, "low": low, "high": high, "mid": mid, "mid_value": arr[mid], "next_low": next_low, "next_high": next_high, "target": target, "decision": decision, "element_states": states},
                )
            )
            low, high = next_low, next_high

        final_states = ["found" if i == low else "discarded" for i in range(len(arr))]
        frames.append(
            SimulationStepFrame(
                step_index=len(frames) + 1,
                operation_performed="converged",
                explanation=f"Converged at low == high == {low}. {btype.title()} bound index is {low}.",
                variables={"bound_index": low, "bound_type": btype, "target": target},
                data_structure_state={"array": list(arr), "element_states": final_states},
                state={"iteration": len(frames) + 1, "low": low, "high": high, "final_index": low, "found": True, "element_states": final_states},
            )
        )
        return init, frames
