"""Deterministic Recursion and Dynamic Programming simulators."""

from __future__ import annotations

from typing import Any

from app.modules.dsa_catalog.simulators import simulate_dp_climbing_stairs
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator
from app.simulators.validators import validate_int, validate_int_list


class RecursionSimulator(AlgorithmSimulator):
    """Deterministic recursion call-stack trace simulator (factorial & fibonacci)."""

    @property
    def algorithm_id(self) -> str:
        return "recursion"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("recursion",)

    @property
    def viz_type(self) -> str:
        return "call_stack"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(n)", time_average="O(n)", time_worst="O(n) factorial / O(2^n) naive fib",
            space="O(n)", notes="Explicitly models push/unwind call-stack frames.",
        )

    def default_input(self) -> dict[str, Any]:
        return {"function": "factorial", "n": 4}

    def input_schema_description(self) -> str:
        return '{"function": "factorial | fibonacci", "n": "int (0..8)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        fn = str(raw_input.get("function", "factorial")).lower()
        if fn not in {"factorial", "fibonacci"}:
            fn = "factorial"
        max_n = 10 if fn == "factorial" else 6
        n = validate_int(raw_input.get("n", 4), field="n", minimum=0, maximum=max_n)
        return {"function": fn, "n": n}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        fn, n = validated_input["function"], validated_input["n"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Ready to trace recursive {fn}({n}) call stack.",
            "variables": {"function": fn, "n": n, "call_stack": []},
            "data_structure_state": {"call_stack": []},
            "state": {"iteration": 0, "call_stack": [], "result": None},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        fn, n = validated_input["function"], validated_input["n"]
        init = self.initial_state(validated_input)
        call_stack: list[str] = []
        frames: list[SimulationStepFrame] = []

        def _fact(k: int) -> int:
            call_stack.append(f"fact({k})")
            if k <= 1:
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="base_case",
                        explanation=f"Base case reached: fact({k}) returns 1. Stack={list(call_stack)}.",
                        variables={"k": k, "return_value": 1, "call_stack": list(call_stack)},
                        data_structure_state={"call_stack": list(call_stack)},
                        state={"iteration": len(frames) + 1, "call_stack": list(call_stack), "result": 1},
                    )
                )
                call_stack.pop()
                return 1
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="push_frame",
                    explanation=f"Call fact({k}): needs fact({k - 1}) first. Stack={list(call_stack)}.",
                    variables={"k": k, "call_stack": list(call_stack)},
                    data_structure_state={"call_stack": list(call_stack)},
                    state={"iteration": len(frames) + 1, "call_stack": list(call_stack)},
                )
            )
            sub = _fact(k - 1)
            res = k * sub
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="unwind_return",
                    explanation=f"Unwind fact({k}): {k} * {sub} = {res}.",
                    variables={"k": k, "return_value": res, "call_stack": list(call_stack)},
                    data_structure_state={"call_stack": list(call_stack)},
                    state={"iteration": len(frames) + 1, "call_stack": list(call_stack), "result": res},
                )
            )
            call_stack.pop()
            return res

        def _fib(k: int) -> int:
            call_stack.append(f"fib({k})")
            if k <= 1:
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="base_case",
                        explanation=f"Base case fib({k}) -> {k}. Stack={list(call_stack)}.",
                        variables={"k": k, "return_value": k, "call_stack": list(call_stack)},
                        data_structure_state={"call_stack": list(call_stack)},
                        state={"iteration": len(frames) + 1, "call_stack": list(call_stack), "result": k},
                    )
                )
                call_stack.pop()
                return k
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="push_frame",
                    explanation=f"Call fib({k}) = fib({k-1}) + fib({k-2}). Stack={list(call_stack)}.",
                    variables={"k": k, "call_stack": list(call_stack)},
                    data_structure_state={"call_stack": list(call_stack)},
                    state={"iteration": len(frames) + 1, "call_stack": list(call_stack)},
                )
            )
            res = _fib(k - 1) + _fib(k - 2)
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="unwind_return",
                    explanation=f"Unwind fib({k}) returns {res}.",
                    variables={"k": k, "return_value": res, "call_stack": list(call_stack)},
                    data_structure_state={"call_stack": list(call_stack)},
                    state={"iteration": len(frames) + 1, "call_stack": list(call_stack), "result": res},
                )
            )
            call_stack.pop()
            return res

        _fact(n) if fn == "factorial" else _fib(n)
        return init, frames


class DPClimbingStairsSimulator(AlgorithmSimulator):
    """Deterministic 1D DP Climbing Stairs simulator."""

    @property
    def algorithm_id(self) -> str:
        return "dp_climbing_stairs"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("dp_1d", "dp_climbing_stairs")

    @property
    def viz_type(self) -> str:
        return "dp_table"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(n)", time_average="O(n)", time_worst="O(n)", space="O(n)", notes="Bottom-up 1D DP table.")

    def default_input(self) -> dict[str, Any]:
        return {"n": 5}

    def input_schema_description(self) -> str:
        return '{"n": "int (1..20)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        n = validate_int(raw_input.get("n", 5), field="n", minimum=1, maximum=20)
        return {"n": n}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        n = validated_input["n"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Allocated 1D DP table of size {n + 1} initialized to None.",
            "variables": {"n": n, "dp": [None] * (n + 1)},
            "data_structure_state": {"dp": [None] * (n + 1), "active_index": None, "dependencies": []},
            "state": {"iteration": 0, "n": n, "dp": [None] * (n + 1), "active_index": None, "dependencies": []},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        n = validated_input["n"]
        init = self.initial_state(validated_input)
        raw_steps = simulate_dp_climbing_stairs(n)
        frames = [
            SimulationStepFrame(
                step_index=idx,
                operation_performed="init_base_cases" if idx == 1 else "compute_dp_cell",
                explanation=s["decision"],
                variables={"active_index": s["active_index"], "dependencies": s["dependencies"], "dp": list(s["dp"])},
                data_structure_state={"dp": list(s["dp"]), "active_index": s["active_index"], "dependencies": s["dependencies"]},
                state=s,
            )
            for idx, s in enumerate(raw_steps, start=1)
        ]
        return init, frames


class DPCoinChangeSimulator(AlgorithmSimulator):
    """Deterministic Coin Change bottom-up DP simulator."""

    @property
    def algorithm_id(self) -> str:
        return "coin_change"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("coin_change",)

    @property
    def viz_type(self) -> str:
        return "dp_table"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(amount * coins)", time_average="O(amount * coins)", time_worst="O(amount * coins)", space="O(amount)", notes="Minimum coins per sub-amount.")

    def default_input(self) -> dict[str, Any]:
        return {"coins": [1, 3, 4], "amount": 6}

    def input_schema_description(self) -> str:
        return '{"coins": "list[int] (1..10 positive ints)", "amount": "int (0..30)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        coins = validate_int_list(raw_input.get("coins", [1, 3, 4]), field="coins", min_len=1, max_len=10)
        coins = [c for c in coins if c > 0] or [1]
        amount = validate_int(raw_input.get("amount", 6), field="amount", minimum=0, maximum=30)
        return {"coins": coins, "amount": amount}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        amount = validated_input["amount"]
        dp = [0] + [None] * amount
        return {
            "operation_performed": "initialize",
            "explanation": f"Set dp[0] = 0; remaining amounts 1..{amount} initialized to inf.",
            "variables": {"coins": validated_input["coins"], "amount": amount, "dp": dp},
            "data_structure_state": {"dp": dp, "active_index": 0, "dependencies": []},
            "state": {"iteration": 0, "dp": dp, "active_index": 0, "dependencies": []},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        coins = validated_input["coins"]
        amount = validated_input["amount"]
        init = self.initial_state(validated_input)
        inf = amount + 1
        dp: list[int | None] = [0] + [None] * amount
        numeric_dp = [0] + [inf] * amount
        frames: list[SimulationStepFrame] = []

        for x in range(1, amount + 1):
            deps = [x - c for c in coins if c <= x]
            best = inf
            best_coin = None
            for c in coins:
                if c <= x and 1 + numeric_dp[x - c] < best:
                    best = 1 + numeric_dp[x - c]
                    best_coin = c
            numeric_dp[x] = best
            dp[x] = best if best <= amount else -1
            expl = (
                f"dp[{x}] = 1 + dp[{x - best_coin}] = {dp[x]} (using coin {best_coin})."
                if best_coin is not None and best <= amount
                else f"dp[{x}] = -1 (unreachable with coins {coins})."
            )
            frames.append(
                SimulationStepFrame(
                    step_index=x,
                    operation_performed="compute_dp_cell",
                    explanation=expl,
                    variables={"amount_idx": x, "best_coin": best_coin, "dp": list(dp)},
                    data_structure_state={"dp": list(dp), "active_index": x, "dependencies": deps},
                    state={"iteration": x, "dp": list(dp), "active_index": x, "dependencies": deps, "decision": expl},
                )
            )
        return init, frames


class DPKnapsackSimulator(AlgorithmSimulator):
    """Deterministic 0/1 Knapsack 2D DP simulator."""

    @property
    def algorithm_id(self) -> str:
        return "knapsack"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("knapsack",)

    @property
    def viz_type(self) -> str:
        return "dp_2d_table"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(n * W)", time_average="O(n * W)", time_worst="O(n * W)", space="O(n * W)", notes="Take-or-skip 2D DP table.")

    def default_input(self) -> dict[str, Any]:
        return {"weights": [1, 3, 4], "values": [15, 20, 30], "capacity": 4}

    def input_schema_description(self) -> str:
        return '{"weights": "list[int] (1..8)", "values": "list[int] (matching length)", "capacity": "int (1..15)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        weights = validate_int_list(raw_input.get("weights", [1, 3, 4]), field="weights", min_len=1, max_len=8)
        values = validate_int_list(raw_input.get("values", [15, 20, 30]), field="values", min_len=len(weights), max_len=len(weights))
        cap = validate_int(raw_input.get("capacity", 4), field="capacity", minimum=1, maximum=15)
        return {"weights": weights, "values": values, "capacity": cap}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        n, cap = len(validated_input["weights"]), validated_input["capacity"]
        table = [[0] * (cap + 1) for _ in range(n + 1)]
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized ({n + 1}) x ({cap + 1}) Knapsack DP table with 0 base cases.",
            "variables": {"capacity": cap, "table": table},
            "data_structure_state": {"table": table, "active_cell": [0, 0]},
            "state": {"iteration": 0, "table": table, "active_cell": [0, 0]},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        weights = validated_input["weights"]
        values = validated_input["values"]
        cap = validated_input["capacity"]
        init = self.initial_state(validated_input)
        n = len(weights)
        table = [[0] * (cap + 1) for _ in range(n + 1)]
        frames: list[SimulationStepFrame] = []

        for i in range(1, n + 1):
            wt, val = weights[i - 1], values[i - 1]
            for w in range(1, cap + 1):
                skip = table[i - 1][w]
                take = val + table[i - 1][w - wt] if wt <= w else -1
                table[i][w] = max(skip, take)
                expl = (
                    f"Item {i} (w={wt}, v={val}), cap={w}: max(skip={skip}, take={take}) = {table[i][w]}."
                    if wt <= w
                    else f"Item {i} (w={wt}) > cap={w}: must skip -> {skip}."
                )
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="take_item" if take > skip else "skip_item",
                        explanation=expl,
                        variables={"item": i, "weight": wt, "value": val, "cap": w, "cell_value": table[i][w]},
                        data_structure_state={"table": [list(r) for r in table], "active_cell": [i, w]},
                        state={"iteration": len(frames) + 1, "table": [list(r) for r in table], "active_cell": [i, w], "decision": expl},
                    )
                )
        return init, frames


class DPGridSimulator(AlgorithmSimulator):
    """Deterministic 2D Grid Unique Paths DP simulator."""

    @property
    def algorithm_id(self) -> str:
        return "dp_2d"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("dp_2d",)

    @property
    def viz_type(self) -> str:
        return "dp_2d_table"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(R * C)", time_average="O(R * C)", time_worst="O(R * C)", space="O(R * C)", notes="Unique paths bottom-up 2D grid.")

    def default_input(self) -> dict[str, Any]:
        return {"rows": 3, "cols": 4}

    def input_schema_description(self) -> str:
        return '{"rows": "int (1..8)", "cols": "int (1..8)"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        rows = validate_int(raw_input.get("rows", 3), field="rows", minimum=1, maximum=8)
        cols = validate_int(raw_input.get("cols", 4), field="cols", minimum=1, maximum=8)
        return {"rows": rows, "cols": cols}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        rows, cols = validated_input["rows"], validated_input["cols"]
        table = [[1 if r == 0 or c == 0 else 0 for c in range(cols)] for r in range(rows)]
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized {rows}x{cols} grid with base cases = 1 along top row and left column.",
            "variables": {"rows": rows, "cols": cols, "table": table},
            "data_structure_state": {"table": table, "active_cell": [0, 0]},
            "state": {"iteration": 0, "table": table, "active_cell": [0, 0]},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        rows, cols = validated_input["rows"], validated_input["cols"]
        init = self.initial_state(validated_input)
        table = [[1 if r == 0 or c == 0 else 0 for c in range(cols)] for r in range(rows)]
        frames: list[SimulationStepFrame] = []

        for r in range(1, rows):
            for c in range(1, cols):
                table[r][c] = table[r - 1][c] + table[r][c - 1]
                expl = f"dp[{r}][{c}] = dp[{r-1}][{c}] ({table[r-1][c]}) + dp[{r}][{c-1}] ({table[r][c-1]}) = {table[r][c]}."
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="fill_grid_cell",
                        explanation=expl,
                        variables={"row": r, "col": c, "value": table[r][c]},
                        data_structure_state={"table": [list(row) for row in table], "active_cell": [r, c]},
                        state={"iteration": len(frames) + 1, "table": [list(row) for row in table], "active_cell": [r, c], "decision": expl},
                    )
                )
        if not frames:
            frames.append(
                SimulationStepFrame(
                    step_index=1,
                    operation_performed="base_case_only",
                    explanation="Single row/column grid -> answer is 1 path.",
                    variables={"value": 1},
                    data_structure_state={"table": [list(row) for row in table], "active_cell": [rows - 1, cols - 1]},
                    state={"iteration": 1, "table": [list(row) for row in table], "active_cell": [rows - 1, cols - 1]},
                )
            )
        return init, frames
