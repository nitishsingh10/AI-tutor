"""Deterministic sorting simulators: Bubble, Selection, Insertion, Merge, Quick Sort."""

from __future__ import annotations

from typing import Any

from app.modules.dsa_catalog.simulators import simulate_bubble_sort
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator
from app.simulators.validators import validate_int_list


class _BaseSortingSimulator(AlgorithmSimulator):
    """Shared validation, initial state, and frame construction for array sorting algorithms."""

    @property
    def viz_type(self) -> str:
        return "sorting"

    def default_input(self) -> dict[str, Any]:
        return {"array": [29, 10, 14, 37, 13]}

    def input_schema_description(self) -> str:
        return '{"array": "list[int] (0..32 items)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        arr = validate_int_list(raw_input.get("array", []), field="array", min_len=0, max_len=32)
        return {"array": arr}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        arr = validated_input["array"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized {self.algorithm_id} with array {arr}.",
            "variables": {"length": len(arr), "comparisons": 0, "swaps": 0},
            "data_structure_state": {"values": list(arr), "comparing": []},
            "state": {"iteration": 0, "values": list(arr), "comparing": [], "sorted_from": len(arr)},
        }

    def _frame(
        self,
        *,
        step_index: int,
        op: str,
        explanation: str,
        values: list[int],
        comparing: list[int],
        variables: dict[str, Any],
        extra_state: dict[str, Any] | None = None,
    ) -> SimulationStepFrame:
        state = {
            "iteration": step_index,
            "values": list(values),
            "comparing": list(comparing),
            "decision": explanation,
            **(extra_state or {}),
        }
        return SimulationStepFrame(
            step_index=step_index,
            operation_performed=op,
            explanation=explanation,
            variables=variables,
            data_structure_state={"values": list(values), "comparing": list(comparing)},
            state=state,
        )


class BubbleSortSimulator(_BaseSortingSimulator):
    @property
    def algorithm_id(self) -> str:
        return "bubble_sort"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("bubble_sort",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n)",
            time_average="O(n^2)",
            time_worst="O(n^2)",
            space="O(1)",
            notes="In-place and stable adjacent-comparison sort.",
        )

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        arr = validated_input["array"]
        init = self.initial_state(validated_input)
        raw_steps = simulate_bubble_sort(arr)
        frames: list[SimulationStepFrame] = []
        swaps = 0
        for idx, s in enumerate(raw_steps, start=1):
            if s.get("swapped"):
                swaps += 1
            op = "complete" if not s["comparing"] else ("swap" if s["swapped"] else "compare_keep")
            frames.append(
                self._frame(
                    step_index=idx,
                    op=op,
                    explanation=f"{s['comparison']}. {s['decision']}",
                    values=s["values"],
                    comparing=s["comparing"],
                    variables={"pass_num": s["pass_num"], "swapped": s["swapped"], "total_swaps": swaps},
                    extra_state={"pass_num": s["pass_num"], "before_values": s["before_values"], "swapped": s["swapped"], "sorted_from": s["sorted_from"]},
                )
            )
        return init, frames


class SelectionSortSimulator(_BaseSortingSimulator):
    @property
    def algorithm_id(self) -> str:
        return "selection_sort"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("selection_sort",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n^2)",
            time_average="O(n^2)",
            time_worst="O(n^2)",
            space="O(1)",
            notes="Performs at most n - 1 swaps; not stable by default.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [64, 25, 12, 22, 11]}

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        a = list(validated_input["array"])
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []
        n = len(a)
        swaps = 0

        for i in range(max(0, n - 1)):
            min_idx = i
            for j in range(i + 1, n):
                is_smaller = a[j] < a[min_idx]
                if is_smaller:
                    min_idx = j
                frames.append(
                    self._frame(
                        step_index=len(frames) + 1,
                        op="update_min" if is_smaller else "scan_suffix",
                        explanation=f"Pass {i + 1}: compare arr[{j}]={a[j]} with current min -> min index is {min_idx} ({a[min_idx]}).",
                        values=a,
                        comparing=[min_idx, j],
                        variables={"pass_num": i + 1, "i": i, "j": j, "min_idx": min_idx, "swaps": swaps},
                        extra_state={"sorted_until": i, "min_idx": min_idx},
                    )
                )
            if min_idx != i:
                a[i], a[min_idx] = a[min_idx], a[i]
                swaps += 1
            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="place_minimum",
                    explanation=f"Place minimum {a[i]} into index {i} -> {a}.",
                    values=a,
                    comparing=[i, min_idx],
                    variables={"pass_num": i + 1, "placed_index": i, "placed_value": a[i], "swaps": swaps},
                    extra_state={"sorted_until": i + 1, "min_idx": i},
                )
            )

        frames.append(
            self._frame(
                step_index=len(frames) + 1,
                op="complete",
                explanation=f"Selection Sort complete: {a}.",
                values=a,
                comparing=[],
                variables={"swaps": swaps},
                extra_state={"sorted_until": n},
            )
        )
        return init, frames


class InsertionSortSimulator(_BaseSortingSimulator):
    @property
    def algorithm_id(self) -> str:
        return "insertion_sort"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("insertion_sort",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n)",
            time_average="O(n^2)",
            time_worst="O(n^2)",
            space="O(1)",
            notes="Adaptive and stable; optimal for small or nearly sorted arrays.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [12, 11, 13, 5, 6]}

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        a = list(validated_input["array"])
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []
        n = len(a)
        shifts = 0

        for i in range(1, n):
            key = a[i]
            j = i - 1
            while j >= 0 and a[j] > key:
                a[j + 1] = a[j]
                shifts += 1
                frames.append(
                    self._frame(
                        step_index=len(frames) + 1,
                        op="shift_right",
                        explanation=f"Key {key} < {a[j]}: shift {a[j]} from index {j} to {j + 1}.",
                        values=a,
                        comparing=[j, j + 1],
                        variables={"i": i, "j": j, "key": key, "shifts": shifts},
                        extra_state={"sorted_prefix_end": i, "key": key},
                    )
                )
                j -= 1
            a[j + 1] = key
            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="insert_key",
                    explanation=f"Insert key {key} at index {j + 1} -> {a}.",
                    values=a,
                    comparing=[j + 1],
                    variables={"i": i, "inserted_at": j + 1, "key": key, "shifts": shifts},
                    extra_state={"sorted_prefix_end": i + 1, "key": key},
                )
            )

        frames.append(
            self._frame(
                step_index=len(frames) + 1,
                op="complete",
                explanation=f"Insertion Sort complete: {a}.",
                values=a,
                comparing=[],
                variables={"shifts": shifts},
                extra_state={"sorted_prefix_end": n},
            )
        )
        return init, frames


class MergeSortSimulator(_BaseSortingSimulator):
    @property
    def algorithm_id(self) -> str:
        return "merge_sort"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("merge_sort",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n log n)",
            time_average="O(n log n)",
            time_worst="O(n log n)",
            space="O(n)",
            notes="Divide-and-conquer, guaranteed O(n log n) and stable.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [38, 27, 43, 3, 9, 82, 10]}

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        a = list(validated_input["array"])
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []

        def _merge_sort(left: int, right: int, depth: int) -> None:
            if left >= right:
                return
            mid = (left + right) // 2
            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="split",
                    explanation=f"Divide range [{left}..{right}] at mid={mid} into [{left}..{mid}] and [{mid + 1}..{right}].",
                    values=a,
                    comparing=[left, mid, right],
                    variables={"left": left, "mid": mid, "right": right, "depth": depth},
                    extra_state={"active_range": [left, right], "mid": mid},
                )
            )
            _merge_sort(left, mid, depth + 1)
            _merge_sort(mid + 1, right, depth + 1)

            left_part = a[left : mid + 1]
            right_part = a[mid + 1 : right + 1]
            merged: list[int] = []
            i = j = 0
            while i < len(left_part) and j < len(right_part):
                if left_part[i] <= right_part[j]:
                    merged.append(left_part[i])
                    i += 1
                else:
                    merged.append(right_part[j])
                    j += 1
            merged.extend(left_part[i:])
            merged.extend(right_part[j:])
            a[left : right + 1] = merged

            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="merge",
                    explanation=f"Merge {left_part} and {right_part} into [{left}..{right}] -> {merged}.",
                    values=a,
                    comparing=list(range(left, right + 1)),
                    variables={"left": left, "mid": mid, "right": right, "merged": list(merged), "depth": depth},
                    extra_state={"active_range": [left, right]},
                )
            )

        if len(a) > 1:
            _merge_sort(0, len(a) - 1, 0)

        frames.append(
            self._frame(
                step_index=len(frames) + 1,
                op="complete",
                explanation=f"Merge Sort complete: {a}.",
                values=a,
                comparing=[],
                variables={"sorted": list(a)},
            )
        )
        return init, frames


class QuickSortSimulator(_BaseSortingSimulator):
    @property
    def algorithm_id(self) -> str:
        return "quick_sort"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("quick_sort",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n log n)",
            time_average="O(n log n)",
            time_worst="O(n^2)",
            space="O(log n)",
            notes="In-place Lomuto partition around pivot; O(n^2) on pathological sorted pivots without randomization.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"array": [10, 80, 30, 90, 40, 50, 70]}

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        a = list(validated_input["array"])
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []

        def _qs(low: int, high: int) -> None:
            if low >= high:
                return
            pivot = a[high]
            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="select_pivot",
                    explanation=f"Partition range [{low}..{high}] using pivot arr[{high}] = {pivot}.",
                    values=a,
                    comparing=[high],
                    variables={"low": low, "high": high, "pivot": pivot, "pivot_idx": high},
                    extra_state={"active_range": [low, high], "pivot_idx": high},
                )
            )
            i = low
            for j in range(low, high):
                if a[j] <= pivot:
                    if i != j:
                        a[i], a[j] = a[j], a[i]
                    frames.append(
                        self._frame(
                            step_index=len(frames) + 1,
                            op="partition_swap",
                            explanation=f"arr[{j}] <= pivot {pivot}: place at boundary index {i}, advance i={i + 1}.",
                            values=a,
                            comparing=[i, j, high],
                            variables={"low": low, "high": high, "pivot": pivot, "i": i + 1, "j": j},
                        )
                    )
                    i += 1
            a[i], a[high] = a[high], a[i]
            frames.append(
                self._frame(
                    step_index=len(frames) + 1,
                    op="place_pivot",
                    explanation=f"Place pivot {pivot} at final sorted index {i} -> {a}.",
                    values=a,
                    comparing=[i],
                    variables={"pivot": pivot, "pivot_final_index": i, "low": low, "high": high},
                    extra_state={"pivot_final_index": i},
                )
            )
            _qs(low, i - 1)
            _qs(i + 1, high)

        if len(a) > 1:
            _qs(0, len(a) - 1)

        frames.append(
            self._frame(
                step_index=len(frames) + 1,
                op="complete",
                explanation=f"Quick Sort complete: {a}.",
                values=a,
                comparing=[],
                variables={"sorted": list(a)},
            )
        )
        return init, frames
