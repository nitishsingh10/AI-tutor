"""Deterministic execution simulators for every built-in DSA module."""

from __future__ import annotations

from typing import Any


def simulate_two_pointers(array: list[int], target: int) -> list[dict[str, Any]]:
    left, right = 0, len(array) - 1
    steps: list[dict[str, Any]] = []
    step_num = 0
    while left < right:
        step_num += 1
        current_sum = array[left] + array[right]
        element_states = [
            "discarded" if (i < left or i > right) else "active"
            for i in range(len(array))
        ]
        if current_sum == target:
            element_states[left] = "found"
            element_states[right] = "found"
            steps.append({
                "iteration": step_num,
                "left": left,
                "right": right,
                "current_sum": current_sum,
                "target": target,
                "found": True,
                "comparison": f"array[{left}] ({array[left]}) + array[{right}] ({array[right]}) = {current_sum} == {target}",
                "decision": f"Pair found at indices ({left}, {right}).",
                "element_states": element_states,
            })
            break
        element_states[left] = "pointer"
        element_states[right] = "pointer"
        if current_sum < target:
            decision = f"{current_sum} < {target}: sum too small, increment left = {left + 1}."
            next_left, next_right = left + 1, right
        else:
            decision = f"{current_sum} > {target}: sum too large, decrement right = {right - 1}."
            next_left, next_right = left, right - 1
        steps.append({
            "iteration": step_num,
            "left": left,
            "right": right,
            "current_sum": current_sum,
            "target": target,
            "found": False,
            "comparison": f"array[{left}] ({array[left]}) + array[{right}] ({array[right]}) = {current_sum}",
            "decision": decision,
            "element_states": element_states,
        })
        left, right = next_left, next_right
    return steps


def simulate_sliding_window(array: list[int], k: int) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    best_sum = float("-inf")
    best_range = [0, k - 1]
    window_sum = sum(array[:k])
    for start in range(len(array) - k + 1):
        end = start + k - 1
        if start > 0:
            window_sum = window_sum - array[start - 1] + array[end]
        is_new_best = window_sum > best_sum
        if is_new_best:
            best_sum = window_sum
            best_range = [start, end]
        element_states = [
            ("found" if is_new_best else "window") if start <= i <= end else "discarded"
            for i in range(len(array))
        ]
        steps.append({
            "iteration": start + 1,
            "window_start": start,
            "window_end": end,
            "window_sum": window_sum,
            "best_sum": int(best_sum),
            "best_range": list(best_range),
            "comparison": f"Window [{start}..{end}] = {array[start : end + 1]} -> sum = {window_sum}",
            "decision": (
                f"New maximum sum {window_sum}!"
                if is_new_best
                else f"Max remains {int(best_sum)} (at [{best_range[0]}..{best_range[1]}])."
            ),
            "element_states": element_states,
        })
    return steps


def simulate_bubble_sort(array: list[int]) -> list[dict[str, Any]]:
    arr = list(array)
    n = len(arr)
    steps: list[dict[str, Any]] = []
    step_num = 0
    for i in range(n - 1):
        for j in range(n - 1 - i):
            step_num += 1
            swapped = arr[j] > arr[j + 1]
            comparing = [j, j + 1]
            before = list(arr)
            if swapped:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
            sorted_from = n - i
            steps.append({
                "iteration": step_num,
                "pass_num": i + 1,
                "values": list(arr),
                "before_values": before,
                "comparing": comparing,
                "swapped": swapped,
                "sorted_from": sorted_from,
                "comparison": f"Compare index {j} ({before[j]}) and index {j + 1} ({before[j + 1]})",
                "decision": (
                    f"{before[j]} > {before[j + 1]} -> Swap to {arr[j]}, {arr[j + 1]}"
                    if swapped
                    else f"{before[j]} <= {before[j + 1]} -> Keep order"
                ),
            })
    steps.append({
        "iteration": step_num + 1,
        "pass_num": n,
        "values": list(arr),
        "before_values": list(arr),
        "comparing": [],
        "swapped": False,
        "sorted_from": 0,
        "comparison": "All passes complete",
        "decision": f"Array fully sorted: {arr}",
    })
    return steps


def simulate_valid_parentheses(expr: str) -> list[dict[str, Any]]:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    steps: list[dict[str, Any]] = []
    for idx, ch in enumerate(expr):
        if ch in "([{":
            stack.append(ch)
            action = "push"
            decision = f"Opening '{ch}': push onto stack."
        else:
            expected = pairs.get(ch, "")
            top = stack.pop() if stack else None
            action = "pop_match" if top == expected else "mismatch"
            decision = (
                f"Closing '{ch}' matches top '{top}': pop from stack."
                if top == expected
                else f"Mismatch at '{ch}'."
            )
        steps.append({
            "iteration": idx + 1,
            "expression": expr,
            "char_index": idx,
            "current_char": ch,
            "action": action,
            "stack": list(stack),
            "decision": decision,
        })
    steps.append({
        "iteration": len(expr) + 1,
        "expression": expr,
        "char_index": len(expr),
        "current_char": "EOF",
        "action": "complete",
        "stack": list(stack),
        "decision": "Stack is empty -> Expression is valid!" if not stack else "Stack non-empty -> Invalid.",
    })
    return steps


def simulate_linked_list_reversal(values: list[int]) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    n = len(values)
    # Track next pointer index for each node (-1 means None)
    next_ptrs = [i + 1 if i + 1 < n else -1 for i in range(n)]
    prev_idx = -1
    curr_idx = 0
    step_num = 0
    while curr_idx != -1:
        step_num += 1
        nxt_idx = next_ptrs[curr_idx]
        next_ptrs[curr_idx] = prev_idx
        steps.append({
            "iteration": step_num,
            "nodes": list(values),
            "next_ptrs": list(next_ptrs),
            "prev_idx": prev_idx,
            "curr_idx": curr_idx,
            "next_idx": nxt_idx,
            "decision": (
                f"Save next={values[nxt_idx] if nxt_idx != -1 else 'None'}; "
                f"point {values[curr_idx]}.next -> {values[prev_idx] if prev_idx != -1 else 'None'}; "
                f"advance prev={values[curr_idx]}, curr={values[nxt_idx] if nxt_idx != -1 else 'None'}."
            ),
        })
        prev_idx = curr_idx
        curr_idx = nxt_idx
    steps.append({
        "iteration": step_num + 1,
        "nodes": list(values),
        "next_ptrs": list(next_ptrs),
        "prev_idx": prev_idx,
        "curr_idx": -1,
        "next_idx": -1,
        "decision": f"curr is None -> Reversal complete! New head is {values[prev_idx]}.",
    })
    return steps


def simulate_graph_bfs() -> dict[str, Any]:
    nodes = [
        {"id": "A", "x": 180, "y": 40},
        {"id": "B", "x": 95, "y": 125},
        {"id": "C", "x": 265, "y": 125},
        {"id": "D", "x": 45, "y": 215},
        {"id": "E", "x": 145, "y": 215},
        {"id": "F", "x": 265, "y": 215},
    ]
    edges = [["A", "B"], ["A", "C"], ["B", "D"], ["B", "E"], ["C", "F"], ["E", "F"]]
    adj = {
        "A": ["B", "C"],
        "B": ["D", "E"],
        "C": ["F"],
        "D": [],
        "E": ["F"],
        "F": [],
    }
    queue = ["A"]
    visited = ["A"]
    order: list[str] = []
    steps: list[dict[str, Any]] = []
    step_num = 0
    while queue:
        step_num += 1
        curr = queue.pop(0)
        order.append(curr)
        newly_queued: list[str] = []
        for nbr in adj[curr]:
            if nbr not in visited:
                visited.append(nbr)
                queue.append(nbr)
                newly_queued.append(nbr)
        steps.append({
            "iteration": step_num,
            "nodes": nodes,
            "edges": edges,
            "current": curr,
            "queue": list(queue),
            "visited": list(visited),
            "order": list(order),
            "newly_queued": newly_queued,
            "decision": (
                f"Dequeue {curr} (visit #{len(order)}). Enqueue unvisited neighbors: {newly_queued or 'none'}."
            ),
        })
    return {"nodes": nodes, "edges": edges, "steps": steps, "order": order}


def simulate_tree_dfs() -> dict[str, Any]:
    # Complete binary tree: 10 -> (5, 15), 5 -> (2, 7), 15 -> (12, 20)
    nodes = [
        {"id": 10, "x": 180, "y": 38, "left": 5, "right": 15},
        {"id": 5, "x": 95, "y": 120, "left": 2, "right": 7},
        {"id": 15, "x": 265, "y": 120, "left": 12, "right": 20},
        {"id": 2, "x": 50, "y": 205, "left": None, "right": None},
        {"id": 7, "x": 140, "y": 205, "left": None, "right": None},
        {"id": 12, "x": 220, "y": 205, "left": None, "right": None},
        {"id": 20, "x": 310, "y": 205, "left": None, "right": None},
    ]
    edges = [[10, 5], [10, 15], [5, 2], [5, 7], [15, 12], [15, 20]]
    by_id = {n["id"]: n for n in nodes}
    stack = [10]
    visited: list[int] = []
    steps: list[dict[str, Any]] = []
    step_num = 0
    while stack:
        step_num += 1
        curr = stack.pop()
        visited.append(curr)
        node = by_id[curr]
        # Push right first so left is popped first (preorder DFS)
        pushed = []
        if node["right"] is not None:
            stack.append(node["right"])
            pushed.append(node["right"])
        if node["left"] is not None:
            stack.append(node["left"])
            pushed.append(node["left"])
        steps.append({
            "iteration": step_num,
            "nodes": nodes,
            "edges": edges,
            "current": curr,
            "stack": list(stack),
            "visited": list(visited),
            "decision": f"Visit {curr} (preorder). Stack now holds {list(stack)}.",
        })
    return {"nodes": nodes, "edges": edges, "steps": steps, "order": visited}


def simulate_dp_climbing_stairs(n: int = 5) -> list[dict[str, Any]]:
    dp = [None] * (n + 1)
    dp[0] = 1
    dp[1] = 1
    steps: list[dict[str, Any]] = [
        {
            "iteration": 1,
            "n": n,
            "dp": list(dp),
            "active_index": 1,
            "dependencies": [0],
            "decision": "Base cases: dp[0] = 1 (stay at step 0), dp[1] = 1 (one 1-step).",
        }
    ]
    for i in range(2, n + 1):
        dp[i] = dp[i - 1] + dp[i - 2]
        steps.append({
            "iteration": i,
            "n": n,
            "dp": list(dp),
            "active_index": i,
            "dependencies": [i - 1, i - 2],
            "decision": f"dp[{i}] = dp[{i-1}] ({dp[i-1]}) + dp[{i-2}] ({dp[i-2]}) = {dp[i]} ways.",
        })
    return steps
