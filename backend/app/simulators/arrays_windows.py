"""Deterministic Two Pointers and Sliding Window simulators."""

from __future__ import annotations

from typing import Any

from app.core.errors import ValidationAppError
from app.modules.dsa_catalog.simulators import simulate_sliding_window, simulate_two_pointers
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator
from app.simulators.validators import validate_int, validate_int_list


class TwoPointersSimulator(AlgorithmSimulator):
    """Deterministic sorted pair-sum Two Pointers simulator."""

    @property
    def algorithm_id(self) -> str:
        return "two_pointers"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("two_pointers",)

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
            notes="Converging opposite-end pointers on a sorted array.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [1, 3, 5, 8, 11, 14], "target": 19}

    def input_schema_description(self) -> str:
        return '{"array": "sorted ascending list[int]", "target": "int"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=2, max_len=64, require_sorted=True)
        target = validate_int(raw_input.get("target"), field="target")
        return {"array": arr, "target": target}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        n = len(arr)
        return {
            "operation_performed": "initialize",
            "explanation": f"Place left=0 ({arr[0]}) and right={n - 1} ({arr[-1]}), searching for pair sum {validated_input['target']}.",
            "variables": {"left": 0, "right": n - 1, "target": validated_input["target"]},
            "data_structure_state": {"array": list(arr), "element_states": ["active"] * n},
            "state": {"iteration": 0, "left": 0, "right": n - 1, "target": validated_input["target"], "element_states": ["active"] * n},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        target = validated_input["target"]
        init = self.initial_state(validated_input)
        raw_steps = simulate_two_pointers(arr, target)
        frames: list[SimulationStepFrame] = []

        for idx, s in enumerate(raw_steps, start=1):
            op = "found_pair" if s["found"] else ("increment_left" if s["current_sum"] < target else "decrement_right")
            frames.append(
                SimulationStepFrame(
                    step_index=idx,
                    operation_performed=op,
                    explanation=f"{s['comparison']}. {s['decision']}",
                    variables={"left": s["left"], "right": s["right"], "current_sum": s["current_sum"], "target": target, "found": s["found"]},
                    data_structure_state={"array": list(arr), "element_states": list(s["element_states"])},
                    state=s,
                )
            )

        if not raw_steps or not raw_steps[-1]["found"]:
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="terminate_no_pair",
                    explanation=f"Pointers met (left >= right). No pair sums to {target}.",
                    variables={"found": False, "target": target},
                    data_structure_state={"array": list(arr), "element_states": ["discarded"] * len(arr)},
                    state={"iteration": len(frames) + 1, "found": False, "element_states": ["discarded"] * len(arr)},
                )
            )
        return init, frames


class SlidingWindowSimulator(AlgorithmSimulator):
    """Deterministic fixed-size Sliding Window maximum subarray sum simulator."""

    @property
    def algorithm_id(self) -> str:
        return "sliding_window"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("sliding_window",)

    @property
    def viz_type(self) -> str:
        return "array_pointers"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n)",
            time_average="O(n)",
            time_worst="O(n)",
            space="O(1)",
            notes="Updates window sum in O(1) per shift by subtracting outgoing and adding incoming element.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [2, 5, 1, 8, 2, 9, 1], "k": 3}

    def input_schema_description(self) -> str:
        return '{"array": "list[int] (1..64 items)", "k": "int (1 <= k <= len(array))"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=1, max_len=64)
        k = validate_int(raw_input.get("k"), field="k", minimum=1, maximum=max(1, len(arr)))
        if k > len(arr):
            raise ValidationAppError("Invalid window size.", [{"field": "k", "issue": "Window size k cannot exceed array length."}])
        return {"array": arr, "k": k}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Prepared Sliding Window of size k={validated_input['k']} over {len(arr)} elements.",
            "variables": {"k": validated_input["k"], "window_start": 0, "window_end": validated_input["k"] - 1},
            "data_structure_state": {"array": list(arr), "element_states": ["active"] * len(arr)},
            "state": {"iteration": 0, "k": validated_input["k"], "element_states": ["active"] * len(arr)},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        k = validated_input["k"]
        init = self.initial_state(validated_input)
        raw_steps = simulate_sliding_window(arr, k)
        frames = [
            SimulationStepFrame(
                step_index=idx,
                operation_performed="initial_window" if idx == 1 else "slide_window",
                explanation=f"{s['comparison']}. {s['decision']}",
                variables={
                    "window_start": s["window_start"],
                    "window_end": s["window_end"],
                    "window_sum": s["window_sum"],
                    "best_sum": s["best_sum"],
                    "best_range": s["best_range"],
                },
                data_structure_state={"array": list(arr), "element_states": list(s["element_states"])},
                state=s,
            )
            for idx, s in enumerate(raw_steps, start=1)
        ]
        return init, frames
