"""Deterministic simulators for Stack, Queue, Expression Evaluation, and Linked Lists."""

from __future__ import annotations

from collections import deque
from typing import Any

from app.core.errors import ValidationAppError
from app.modules.dsa_catalog.simulators import (
    simulate_linked_list_reversal,
    simulate_valid_parentheses,
)
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator
from app.simulators.validators import validate_int, validate_int_list


class StackOperationsSimulator(AlgorithmSimulator):
    """Deterministic LIFO Stack operations simulator."""

    @property
    def algorithm_id(self) -> str:
        return "stacks"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("stacks",)

    @property
    def viz_type(self) -> str:
        return "stack"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)", time_average="O(1)", time_worst="O(1)", space="O(n)",
            notes="Per-operation time complexity for push, pop, and peek.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "operations": [
                {"op": "push", "value": 5},
                {"op": "push", "value": 9},
                {"op": "peek"},
                {"op": "pop"},
                {"op": "push", "value": 2},
                {"op": "pop"},
            ]
        }

    def input_schema_description(self) -> str:
        return '{"operations": [{"op": "push|pop|peek", "value": "int (required for push)"}]}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        ops = raw_input.get("operations")
        if not isinstance(ops, list) or not (1 <= len(ops) <= 40):
            raise ValidationAppError("Invalid stack operations.", [{"field": "operations", "issue": "Must provide 1 to 40 operations."}])
        normalized: list[dict[str, Any]] = []
        for idx, item in enumerate(ops):
            if not isinstance(item, dict) or item.get("op") not in {"push", "pop", "peek"}:
                raise ValidationAppError("Invalid stack operation.", [{"field": f"operations[{idx}]", "issue": "op must be 'push', 'pop', or 'peek'."}])
            op = item["op"]
            if op == "push":
                val = validate_int(item.get("value"), field=f"operations[{idx}].value")
                normalized.append({"op": "push", "value": val})
            else:
                normalized.append({"op": op})
        return {"operations": normalized}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        return {
            "operation_performed": "initialize",
            "explanation": "Initialized empty LIFO Stack [].",
            "variables": {"stack": [], "size": 0, "top": None},
            "data_structure_state": {"stack": []},
            "state": {"iteration": 0, "stack": [], "action": "init"},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        init = self.initial_state(validated_input)
        stack: list[int] = []
        frames: list[SimulationStepFrame] = []

        for idx, item in enumerate(validated_input["operations"], start=1):
            op = item["op"]
            returned = None
            if op == "push":
                val = item["value"]
                stack.append(val)
                expl = f"push({val}): placed {val} on top of stack -> {stack}."
            elif op == "pop":
                if not stack:
                    expl = "pop(): stack underflow (stack is empty)."
                    op = "underflow"
                else:
                    returned = stack.pop()
                    expl = f"pop(): removed top element {returned} -> {stack}."
            else:
                if not stack:
                    expl = "peek(): stack is empty (None)."
                else:
                    returned = stack[-1]
                    expl = f"peek(): top element is {returned}."

            frames.append(
                SimulationStepFrame(
                    step_index=idx,
                    operation_performed=op,
                    explanation=expl,
                    variables={"stack": list(stack), "size": len(stack), "top": stack[-1] if stack else None, "returned": returned},
                    data_structure_state={"stack": list(stack)},
                    state={"iteration": idx, "action": op, "stack": list(stack), "returned": returned, "decision": expl},
                )
            )
        return init, frames


class ExpressionEvaluationSimulator(AlgorithmSimulator):
    """Deterministic Stack Valid Parentheses expression simulator."""

    @property
    def algorithm_id(self) -> str:
        return "expression_evaluation"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("expression_evaluation",)

    @property
    def viz_type(self) -> str:
        return "stack"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(n)", time_average="O(n)", time_worst="O(n)", space="O(n)", notes="Single linear scan.")

    def default_input(self) -> dict[str, Any]:
        return {"expression": "{[()]}"}

    def input_schema_description(self) -> str:
        return '{"expression": "string of (), [], {} (1..64 chars)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        expr = raw_input.get("expression")
        if not isinstance(expr, str) or not (1 <= len(expr) <= 64) or any(ch not in "()[]{}" for ch in expr):
            raise ValidationAppError("Invalid bracket expression.", [{"field": "expression", "issue": "Must be a 1-64 char string containing only (), [], {}."}])
        return {"expression": expr}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        return {
            "operation_performed": "initialize",
            "explanation": f"Ready to validate '{validated_input['expression']}' with an empty LIFO stack.",
            "variables": {"expression": validated_input["expression"], "char_index": -1, "stack": []},
            "data_structure_state": {"expression": validated_input["expression"], "stack": []},
            "state": {"iteration": 0, "expression": validated_input["expression"], "char_index": -1, "stack": [], "action": "init"},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        expr = validated_input["expression"]
        init = self.initial_state(validated_input)
        raw_steps = simulate_valid_parentheses(expr)
        frames = [
            SimulationStepFrame(
                step_index=idx,
                operation_performed=s["action"],
                explanation=s["decision"],
                variables={"char_index": s["char_index"], "current_char": s["current_char"], "stack": list(s["stack"])},
                data_structure_state={"expression": expr, "stack": list(s["stack"])},
                state=s,
            )
            for idx, s in enumerate(raw_steps, start=1)
        ]
        return init, frames


class QueueOperationsSimulator(AlgorithmSimulator):
    """Deterministic FIFO Queue operations simulator."""

    @property
    def algorithm_id(self) -> str:
        return "queues"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("queues",)

    @property
    def viz_type(self) -> str:
        return "queue"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)", time_average="O(1)", time_worst="O(1)", space="O(n)",
            notes="O(1) enqueue and dequeue using deque/linked queue.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "operations": [
                {"op": "enqueue", "value": "A"},
                {"op": "enqueue", "value": "B"},
                {"op": "front"},
                {"op": "dequeue"},
                {"op": "enqueue", "value": "C"},
                {"op": "dequeue"},
            ]
        }

    def input_schema_description(self) -> str:
        return '{"operations": [{"op": "enqueue|dequeue|front", "value": "str|int (for enqueue)"}]}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        ops = raw_input.get("operations")
        if not isinstance(ops, list) or not (1 <= len(ops) <= 40):
            raise ValidationAppError("Invalid queue operations.", [{"field": "operations", "issue": "Must provide 1 to 40 operations."}])
        normalized: list[dict[str, Any]] = []
        for idx, item in enumerate(ops):
            if not isinstance(item, dict) or item.get("op") not in {"enqueue", "dequeue", "front"}:
                raise ValidationAppError("Invalid queue operation.", [{"field": f"operations[{idx}]", "issue": "op must be 'enqueue', 'dequeue', or 'front'."}])
            op = item["op"]
            if op == "enqueue":
                val = item.get("value")
                if not isinstance(val, (int, str)) or isinstance(val, bool) or str(val) == "":
                    raise ValidationAppError("Invalid enqueue value.", [{"field": f"operations[{idx}].value", "issue": "Enqueue value must be a non-empty string or int."}])
                normalized.append({"op": "enqueue", "value": val})
            else:
                normalized.append({"op": op})
        return {"operations": normalized}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        return {
            "operation_performed": "initialize",
            "explanation": "Initialized empty FIFO Queue [].",
            "variables": {"queue": [], "size": 0, "front": None},
            "data_structure_state": {"queue": []},
            "state": {"iteration": 0, "queue": [], "action": "init"},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        init = self.initial_state(validated_input)
        q: deque[Any] = deque()
        frames: list[SimulationStepFrame] = []

        for idx, item in enumerate(validated_input["operations"], start=1):
            op = item["op"]
            returned = None
            if op == "enqueue":
                val = item["value"]
                q.append(val)
                expl = f"enqueue({val}): added {val} at rear -> {list(q)}."
            elif op == "dequeue":
                if not q:
                    expl = "dequeue(): queue underflow (empty queue)."
                    op = "underflow"
                else:
                    returned = q.popleft()
                    expl = f"dequeue(): removed front element {returned} -> {list(q)}."
            else:
                if not q:
                    expl = "front(): queue is empty."
                else:
                    returned = q[0]
                    expl = f"front(): front element is {returned}."

            frames.append(
                SimulationStepFrame(
                    step_index=idx,
                    operation_performed=op,
                    explanation=expl,
                    variables={"queue": list(q), "size": len(q), "front": q[0] if q else None, "returned": returned},
                    data_structure_state={"queue": list(q)},
                    state={"iteration": idx, "action": op, "queue": list(q), "returned": returned, "decision": expl},
                )
            )
        return init, frames


class LinkedListOperationsSimulator(AlgorithmSimulator):
    """Deterministic Singly Linked List traversal, insertion/deletion, and reversal simulator."""

    def __init__(self, mode: str = "reversal") -> None:
        self._mode = mode

    @property
    def algorithm_id(self) -> str:
        return {
            "traversal": "singly_linked_lists",
            "mutate": "linked_list_insertion_deletion",
            "reversal": "linked_list_reversal",
        }[self._mode]

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return (self.algorithm_id,)

    @property
    def viz_type(self) -> str:
        return "linked_list"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)" if self._mode == "mutate" else "O(n)",
            time_average="O(n)",
            time_worst="O(n)",
            space="O(1)",
            notes="Pointer-based in-place linked list manipulation.",
        )

    def default_input(self) -> dict[str, Any]:
        if self._mode == "traversal":
            return {"nodes": [10, 20, 30, 40], "mode": "traversal"}
        if self._mode == "mutate":
            return {"nodes": [10, 20, 30], "operations": [{"op": "insert", "index": 1, "value": 15}, {"op": "delete", "index": 2}], "mode": "mutate"}
        return {"nodes": [1, 2, 3, 4], "mode": "reversal"}

    def input_schema_description(self) -> str:
        return '{"nodes": "list[int] (1..24 items)", "operations": "optional list of insert/delete ops"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validate_int_list(raw_input.get("nodes", self.default_input()["nodes"]), field="nodes", min_len=1, max_len=24)
        ops = raw_input.get("operations", self.default_input().get("operations", []))
        if not isinstance(ops, list):
            raise ValidationAppError("Invalid linked list operations.", [{"field": "operations", "issue": "operations must be a list."}])
        mode = raw_input.get("mode", self._mode)
        if mode not in {"traversal", "mutate", "reversal"}:
            mode = self._mode
        return {"nodes": nodes, "operations": ops, "mode": mode}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        next_ptrs = [i + 1 if i + 1 < len(nodes) else -1 for i in range(len(nodes))]
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized Singly Linked List: {' -> '.join(map(str, nodes))} -> None.",
            "variables": {"nodes": list(nodes), "prev_idx": -1, "curr_idx": 0 if nodes else -1},
            "data_structure_state": {"nodes": list(nodes), "next_ptrs": next_ptrs},
            "state": {"iteration": 0, "nodes": list(nodes), "next_ptrs": next_ptrs, "prev_idx": -1, "curr_idx": 0, "next_idx": -1},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = list(validated_input["nodes"])
        mode = validated_input["mode"]
        init = self.initial_state(validated_input)
        frames: list[SimulationStepFrame] = []

        if mode == "reversal":
            raw_steps = simulate_linked_list_reversal(nodes)
            for idx, s in enumerate(raw_steps, start=1):
                frames.append(
                    SimulationStepFrame(
                        step_index=idx,
                        operation_performed="reverse_pointer" if s["curr_idx"] != -1 else "complete",
                        explanation=s["decision"],
                        variables={"prev_idx": s["prev_idx"], "curr_idx": s["curr_idx"], "next_idx": s["next_idx"]},
                        data_structure_state={"nodes": s["nodes"], "next_ptrs": s["next_ptrs"]},
                        state=s,
                    )
                )
            return init, frames

        if mode == "traversal":
            next_ptrs = [i + 1 if i + 1 < len(nodes) else -1 for i in range(len(nodes))]
            visited: list[int] = []
            for idx, val in enumerate(nodes):
                visited.append(val)
                frames.append(
                    SimulationStepFrame(
                        step_index=idx + 1,
                        operation_performed="visit_node",
                        explanation=f"Visit node[{idx}] = {val}; advance curr to {'None' if next_ptrs[idx] == -1 else f'node[{next_ptrs[idx]}]'}",
                        variables={"curr_idx": idx, "current_value": val, "visited": list(visited)},
                        data_structure_state={"nodes": list(nodes), "next_ptrs": next_ptrs},
                        state={"iteration": idx + 1, "nodes": list(nodes), "next_ptrs": next_ptrs, "curr_idx": idx, "prev_idx": idx - 1, "next_idx": next_ptrs[idx]},
                    )
                )
            return init, frames

        # mode == "mutate" (insert / delete)
        cur_nodes = list(nodes)
        for step_idx, op_item in enumerate(validated_input.get("operations", []), start=1):
            op = op_item.get("op")
            idx = int(op_item.get("index", 0))
            if op == "insert":
                val = validate_int(op_item.get("value"), field=f"operations[{step_idx - 1}].value")
                idx = max(0, min(idx, len(cur_nodes)))
                cur_nodes.insert(idx, val)
                expl = f"Insert {val} at position {idx}: link predecessor.next -> {val} -> successor. List: {cur_nodes}."
            elif op == "delete" and cur_nodes:
                idx = max(0, min(idx, len(cur_nodes) - 1))
                removed = cur_nodes.pop(idx)
                expl = f"Delete node at position {idx} (value {removed}): rewire prev.next -> next. List: {cur_nodes}."
            else:
                expl = "No-op on empty list."
            next_ptrs = [i + 1 if i + 1 < len(cur_nodes) else -1 for i in range(len(cur_nodes))]
            frames.append(
                SimulationStepFrame(
                    step_index=step_idx,
                    operation_performed=str(op or "mutate"),
                    explanation=expl,
                    variables={"nodes": list(cur_nodes), "target_index": idx},
                    data_structure_state={"nodes": list(cur_nodes), "next_ptrs": next_ptrs},
                    state={"iteration": step_idx, "nodes": list(cur_nodes), "next_ptrs": next_ptrs, "curr_idx": min(idx, len(cur_nodes) - 1), "prev_idx": idx - 1, "next_idx": -1},
                )
            )
        return init, frames
