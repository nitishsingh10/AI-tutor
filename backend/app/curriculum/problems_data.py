"""Curated DSA practice problems with public examples, hints, starter code, and hidden test cases."""

from __future__ import annotations

from typing import Any

from app.curriculum.catalog_data import TOPICS


def _make_problem(
    *,
    problem_id: str,
    topic_id: str,
    title: str,
    difficulty: str,
    description: str,
    constraints: list[str],
    hints: list[str],
    function_name: str,
    param_names: list[str],
    param_types: dict[str, str],
    return_type: str,
    expected_output_format: str,
    starter_code: dict[str, str],
    public_cases: list[dict[str, Any]],
    hidden_cases: list[dict[str, Any]],
    tags: list[str] | None = None,
) -> dict[str, Any]:
    examples = [
        {
            "input": c["input"],
            "output": c["expected"],
            "explanation": c.get("explanation", ""),
        }
        for c in public_cases
    ]
    test_cases = []
    idx = 0
    for c in public_cases:
        test_cases.append(
            {
                "order_index": idx,
                "input_data": c["input"],
                "expected_output": c["expected"],
                "is_hidden": False,
                "explanation": c.get("explanation"),
            }
        )
        idx += 1
    for c in hidden_cases:
        test_cases.append(
            {
                "order_index": idx,
                "input_data": c["input"],
                "expected_output": c["expected"],
                "is_hidden": True,
                "explanation": None,
            }
        )
        idx += 1

    return {
        "id": problem_id,
        "topic_id": topic_id,
        "title": title,
        "difficulty": difficulty,
        "description": description,
        "constraints": constraints,
        "examples": examples,
        "hints": hints,
        "starter_code": starter_code,
        "expected_output_format": expected_output_format,
        "supported_languages": ["python", "javascript", "cpp", "java"],
        "function_name": function_name,
        "evaluation_strategy": "function_return",
        "tags": tags or [topic_id],
        "reference_solution": {
            "param_names": param_names,
            "param_types": param_types,
            "return_type": return_type,
        },
        "test_cases": test_cases,
    }


PROBLEMS: list[dict[str, Any]] = [
    # =========================================================================
    # Binary Search (Featured Priority: 3 comprehensive problems)
    # =========================================================================
    _make_problem(
        problem_id="binary_search_find_target",
        topic_id="binary_search",
        title="Binary Search — Find Target Index",
        difficulty="easy",
        description=(
            "Given a sorted array of distinct integers `arr` in ascending order and an integer `target`, "
            "return the 0-based index of `target` if it exists in `arr`, or `-1` otherwise.\n\n"
            "Your solution must run in O(log n) time and O(1) auxiliary space."
        ),
        constraints=[
            "0 <= len(arr) <= 10^5",
            "-10^9 <= arr[i], target <= 10^9",
            "arr is sorted in strictly ascending order",
        ],
        hints=[
            "Initialize two pointers `low = 0` and `high = len(arr) - 1`.",
            "Compute `mid = low + (high - low) // 2` and compare `arr[mid]` against `target`.",
            "When discarding the left or right half, use `low = mid + 1` or `high = mid - 1` to avoid infinite loops.",
        ],
        function_name="binary_search",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int",
        expected_output_format="Integer index (0-based), or -1 if target is absent.",
        starter_code={
            "python": (
                "def binary_search(arr: list[int], target: int) -> int:\n"
                "    low, high = 0, len(arr) - 1\n"
                "    # Implement O(log n) binary search\n"
                "    return -1\n"
            ),
            "javascript": (
                "function binary_search(arr, target) {\n"
                "  let low = 0, high = arr.length - 1;\n"
                "  // Implement O(log n) binary search\n"
                "  return -1;\n"
                "}\n"
            ),
            "cpp": (
                "int binary_search(const vector<int>& arr, int target) {\n"
                "    int low = 0, high = (int)arr.size() - 1;\n"
                "    // Implement O(log n) binary search\n"
                "    return -1;\n"
                "}\n"
            ),
            "java": (
                "public static int binary_search(int[] arr, int target) {\n"
                "    int low = 0, high = arr.length - 1;\n"
                "    // Implement O(log n) binary search\n"
                "    return -1;\n"
                "}\n"
            ),
        },
        public_cases=[
            {
                "input": {"arr": [3, 8, 12, 17, 23, 31, 38, 42, 56], "target": 31},
                "expected": 5,
                "explanation": "31 is located at index 5 after inspecting indices 4, 6, and 5.",
            },
            {
                "input": {"arr": [1, 4, 7, 10, 13], "target": 6},
                "expected": -1,
                "explanation": "6 is not present in the array, so return -1.",
            },
        ],
        hidden_cases=[
            {"input": {"arr": [], "target": 9}, "expected": -1},
            {"input": {"arr": [8], "target": 8}, "expected": 0},
            {"input": {"arr": [8], "target": 3}, "expected": -1},
            {"input": {"arr": [2, 5, 9, 14, 18, 21, 27], "target": 2}, "expected": 0},
            {"input": {"arr": [2, 5, 9, 14, 18, 21, 27], "target": 27}, "expected": 6},
            {"input": {"arr": [-10, -3, 0, 5, 9, 12], "target": -3}, "expected": 1},
        ],
        tags=["binary_search", "searching", "featured"],
    ),
    _make_problem(
        problem_id="binary_search_insert_position",
        topic_id="binary_search",
        title="Search Insert Position",
        difficulty="easy",
        description=(
            "Given a sorted array of distinct integers `arr` and a `target` value, return the index if `target` is found. "
            "If not, return the index where it would be inserted in order."
        ),
        constraints=["0 <= len(arr) <= 10^5", "arr is sorted ascending with distinct values"],
        hints=[
            "Run standard Binary Search; if `target` is never matched, consider what `low` points to when the loop exits.",
            "When `low > high`, `low` equals the first index whose value is greater than `target`.",
        ],
        function_name="search_insert",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int",
        expected_output_format="Integer insertion index in [0, len(arr)].",
        starter_code={
            "python": "def search_insert(arr: list[int], target: int) -> int:\n    return 0\n",
            "javascript": "function search_insert(arr, target) {\n  return 0;\n}\n",
            "cpp": "int search_insert(const vector<int>& arr, int target) {\n    return 0;\n}\n",
            "java": "public static int search_insert(int[] arr, int target) {\n    return 0;\n}\n",
        },
        public_cases=[
            {"input": {"arr": [1, 3, 5, 6], "target": 5}, "expected": 2, "explanation": "5 is found at index 2."},
            {"input": {"arr": [1, 3, 5, 6], "target": 2}, "expected": 1, "explanation": "2 would be inserted at index 1."},
        ],
        hidden_cases=[
            {"input": {"arr": [1, 3, 5, 6], "target": 7}, "expected": 4},
            {"input": {"arr": [1, 3, 5, 6], "target": 0}, "expected": 0},
            {"input": {"arr": [], "target": 5}, "expected": 0},
        ],
        tags=["binary_search", "bounds"],
    ),
    _make_problem(
        problem_id="binary_search_peak_element",
        topic_id="binary_search",
        title="Find Peak Index in Mountain Array",
        difficulty="medium",
        description=(
            "Given a mountain array `arr` (strictly increasing up to a single peak and strictly decreasing afterward), "
            "return the index of the peak element in O(log n) time."
        ),
        constraints=["3 <= len(arr) <= 10^5", "arr is guaranteed to be a valid mountain array"],
        hints=[
            "Compare `arr[mid]` with `arr[mid + 1]`.",
            "If `arr[mid] < arr[mid + 1]`, the peak must lie to the right (`low = mid + 1`); otherwise `high = mid`.",
        ],
        function_name="peak_index",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int",
        expected_output_format="Integer index of the maximum element.",
        starter_code={
            "python": "def peak_index(arr: list[int]) -> int:\n    return 0\n",
            "javascript": "function peak_index(arr) {\n  return 0;\n}\n",
            "cpp": "int peak_index(const vector<int>& arr) {\n    return 0;\n}\n",
            "java": "public static int peak_index(int[] arr) {\n    return 0;\n}\n",
        },
        public_cases=[
            {"input": {"arr": [0, 2, 5, 3, 1]}, "expected": 2, "explanation": "5 at index 2 is the peak."},
        ],
        hidden_cases=[
            {"input": {"arr": [1, 3, 2]}, "expected": 1},
            {"input": {"arr": [2, 4, 6, 8, 10, 7, 5, 1]}, "expected": 4},
        ],
        tags=["binary_search", "mountain"],
    ),

    # =========================================================================
    # Other Core DSA Practice Problems
    # =========================================================================
    _make_problem(
        problem_id="linear_search_find",
        topic_id="linear_search",
        title="Linear Search — First Occurrence",
        difficulty="easy",
        description="Return the index of the first occurrence of `target` in `arr`, or `-1` if not found.",
        constraints=["0 <= len(arr) <= 10^5"],
        hints=["Iterate index i from 0 to len(arr) - 1 and return i on first match."],
        function_name="linear_search",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int",
        expected_output_format="0-based index or -1.",
        starter_code={
            "python": "def linear_search(arr: list[int], target: int) -> int:\n    return -1\n",
            "javascript": "function linear_search(arr, target) {\n  return -1;\n}\n",
            "cpp": "int linear_search(const vector<int>& arr, int target) {\n    return -1;\n}\n",
            "java": "public static int linear_search(int[] arr, int target) {\n    return -1;\n}\n",
        },
        public_cases=[{"input": {"arr": [7, 2, 14, 9, 14], "target": 14}, "expected": 2, "explanation": "First 14 is at index 2."}],
        hidden_cases=[
            {"input": {"arr": [], "target": 1}, "expected": -1},
            {"input": {"arr": [4, 5, 6], "target": 9}, "expected": -1},
        ],
    ),
    _make_problem(
        problem_id="lower_bound_first_last",
        topic_id="lower_upper_bound",
        title="Count Occurrences in Sorted Array",
        difficulty="easy",
        description="Given a sorted array `arr` (possibly with duplicates) and `target`, count how many times `target` appears in O(log n) time.",
        constraints=["0 <= len(arr) <= 10^5", "arr is sorted ascending"],
        hints=["Compute `lower_bound(arr, target)` and `upper_bound(arr, target)` and subtract them."],
        function_name="count_occurrences",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int",
        expected_output_format="Integer frequency of target.",
        starter_code={
            "python": "def count_occurrences(arr: list[int], target: int) -> int:\n    return 0\n",
            "javascript": "function count_occurrences(arr, target) {\n  return 0;\n}\n",
            "cpp": "int count_occurrences(const vector<int>& arr, int target) {\n    return 0;\n}\n",
            "java": "public static int count_occurrences(int[] arr, int target) {\n    return 0;\n}\n",
        },
        public_cases=[{"input": {"arr": [1, 2, 4, 4, 4, 7, 9], "target": 4}, "expected": 3, "explanation": "4 appears three times."}],
        hidden_cases=[
            {"input": {"arr": [1, 2, 4, 4, 4, 7, 9], "target": 5}, "expected": 0},
            {"input": {"arr": [], "target": 4}, "expected": 0},
        ],
    ),
    _make_problem(
        problem_id="two_pointers_sorted_pair",
        topic_id="two_pointers",
        title="Two Sum II — Input Array Is Sorted",
        difficulty="easy",
        description="Given a sorted integer array `arr` and `target`, return the 0-based indices `[i, j]` (`i < j`) of the two numbers summing to `target`, or `[]` if none exists.",
        constraints=["0 <= len(arr) <= 10^5", "arr is sorted ascending"],
        hints=["Start `left = 0`, `right = len(arr) - 1`. Increment `left` if sum < target; decrement `right` if sum > target."],
        function_name="two_sum_sorted",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int[]",
        expected_output_format="List of 2 integer indices [i, j] or [].",
        starter_code={
            "python": "def two_sum_sorted(arr: list[int], target: int) -> list[int]:\n    return []\n",
            "javascript": "function two_sum_sorted(arr, target) {\n  return [];\n}\n",
            "cpp": "vector<int> two_sum_sorted(const vector<int>& arr, int target) {\n    return {};\n}\n",
            "java": "public static int[] two_sum_sorted(int[] arr, int target) {\n    return new int[]{};\n}\n",
        },
        public_cases=[{"input": {"arr": [1, 3, 5, 8, 11, 14], "target": 19}, "expected": [2, 5], "explanation": "5 + 14 = 19."}],
        hidden_cases=[
            {"input": {"arr": [2, 7, 11, 15], "target": 9}, "expected": [0, 1]},
            {"input": {"arr": [1, 2, 3], "target": 10}, "expected": []},
        ],
    ),
    _make_problem(
        problem_id="sliding_window_max_sum",
        topic_id="sliding_window",
        title="Maximum Sum Subarray of Size K",
        difficulty="easy",
        description="Given integer array `arr` and window size `k` (`1 <= k <= len(arr)`), return the maximum sum of any contiguous subarray of length `k`.",
        constraints=["1 <= k <= len(arr) <= 10^5"],
        hints=["Compute the first k elements' sum, then slide by adding `arr[i]` and subtracting `arr[i - k]`."],
        function_name="max_window_sum",
        param_names=["arr", "k"],
        param_types={"arr": "int[]", "k": "int"},
        return_type="int",
        expected_output_format="Integer maximum subarray sum.",
        starter_code={
            "python": "def max_window_sum(arr: list[int], k: int) -> int:\n    return 0\n",
            "javascript": "function max_window_sum(arr, k) {\n  return 0;\n}\n",
            "cpp": "int max_window_sum(const vector<int>& arr, int k) {\n    return 0;\n}\n",
            "java": "public static int max_window_sum(int[] arr, int k) {\n    return 0;\n}\n",
        },
        public_cases=[{"input": {"arr": [2, 5, 1, 8, 2, 9, 1], "k": 3}, "expected": 19, "explanation": "[8, 2, 9] sums to 19."}],
        hidden_cases=[
            {"input": {"arr": [-5, -1, -3, -2], "k": 2}, "expected": -4},
            {"input": {"arr": [4, 2, 1, 7, 8, 1, 2, 8, 1, 0], "k": 3}, "expected": 16},
        ],
    ),
    _make_problem(
        problem_id="bubble_sort_impl",
        topic_id="bubble_sort",
        title="Sort Array Using Bubble Sort",
        difficulty="easy",
        description="Return a new ascending-sorted list from `arr` using adjacent swaps (Bubble Sort).",
        constraints=["0 <= len(arr) <= 1000"],
        hints=["Outer pass i from 0 to n-2; inner j from 0 to n-2-i."],
        function_name="sort_array",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int[]",
        expected_output_format="Sorted integer list.",
        starter_code={
            "python": "def sort_array(arr: list[int]) -> list[int]:\n    a = list(arr)\n    return a\n",
            "javascript": "function sort_array(arr) {\n  return [...arr];\n}\n",
            "cpp": "vector<int> sort_array(vector<int> arr) {\n    return arr;\n}\n",
            "java": "public static int[] sort_array(int[] arr) {\n    return arr;\n}\n",
        },
        public_cases=[{"input": {"arr": [29, 10, 14, 37, 13]}, "expected": [10, 13, 14, 29, 37], "explanation": "Ascending order."}],
        hidden_cases=[{"input": {"arr": []}, "expected": []}, {"input": {"arr": [5, -1, 3, 3]}, "expected": [-1, 3, 3, 5]}],
    ),
    _make_problem(
        problem_id="selection_sort_impl",
        topic_id="selection_sort",
        title="Sort Array Using Selection Sort",
        difficulty="easy",
        description="Sort `arr` in ascending order by repeatedly selecting the minimum element from the unsorted suffix.",
        constraints=["0 <= len(arr) <= 1000"],
        hints=["Find min_idx in [i..n-1] and swap with index i."],
        function_name="sort_array",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int[]",
        expected_output_format="Sorted integer list.",
        starter_code={
            "python": "def sort_array(arr: list[int]) -> list[int]:\n    a = list(arr)\n    return a\n",
            "javascript": "function sort_array(arr) {\n  return [...arr];\n}\n",
            "cpp": "vector<int> sort_array(vector<int> arr) {\n    return arr;\n}\n",
            "java": "public static int[] sort_array(int[] arr) {\n    return arr;\n}\n",
        },
        public_cases=[{"input": {"arr": [64, 25, 12, 22, 11]}, "expected": [11, 12, 22, 25, 64], "explanation": "Ascending order."}],
        hidden_cases=[{"input": {"arr": [1]}, "expected": [1]}, {"input": {"arr": [4, 2, 4, 1]}, "expected": [1, 2, 4, 4]}],
    ),
    _make_problem(
        problem_id="insertion_sort_impl",
        topic_id="insertion_sort",
        title="Sort Array Using Insertion Sort",
        difficulty="easy",
        description="Sort `arr` in ascending order by inserting each element into the already-sorted prefix.",
        constraints=["0 <= len(arr) <= 1000"],
        hints=["Save `key = a[i]` and shift `a[j] > key` rightward."],
        function_name="sort_array",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int[]",
        expected_output_format="Sorted integer list.",
        starter_code={
            "python": "def sort_array(arr: list[int]) -> list[int]:\n    a = list(arr)\n    return a\n",
            "javascript": "function sort_array(arr) {\n  return [...arr];\n}\n",
            "cpp": "vector<int> sort_array(vector<int> arr) {\n    return arr;\n}\n",
            "java": "public static int[] sort_array(int[] arr) {\n    return arr;\n}\n",
        },
        public_cases=[{"input": {"arr": [12, 11, 13, 5, 6]}, "expected": [5, 6, 11, 12, 13], "explanation": "Ascending order."}],
        hidden_cases=[{"input": {"arr": []}, "expected": []}, {"input": {"arr": [3, 2, 1]}, "expected": [1, 2, 3]}],
    ),
    _make_problem(
        problem_id="merge_sort_impl",
        topic_id="merge_sort",
        title="Sort Array in O(n log n) — Merge Sort",
        difficulty="medium",
        description="Sort `arr` in ascending order using divide-and-conquer Merge Sort in guaranteed O(n log n) time.",
        constraints=["0 <= len(arr) <= 5*10^4"],
        hints=["Split into halves at `mid = len(arr) // 2`, sort recursively, and merge two sorted halves."],
        function_name="sort_array",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int[]",
        expected_output_format="Sorted integer list.",
        starter_code={
            "python": "def sort_array(arr: list[int]) -> list[int]:\n    return list(arr)\n",
            "javascript": "function sort_array(arr) {\n  return [...arr];\n}\n",
            "cpp": "vector<int> sort_array(vector<int> arr) {\n    return arr;\n}\n",
            "java": "public static int[] sort_array(int[] arr) {\n    return arr;\n}\n",
        },
        public_cases=[{"input": {"arr": [38, 27, 43, 3, 9, 82, 10]}, "expected": [3, 9, 10, 27, 38, 43, 82], "explanation": "Sorted in O(n log n)."}],
        hidden_cases=[{"input": {"arr": [5, 2, 3, 1]}, "expected": [1, 2, 3, 5]}, {"input": {"arr": [-4, 0, -4, 7]}, "expected": [-4, -4, 0, 7]}],
    ),
    _make_problem(
        problem_id="quick_sort_impl",
        topic_id="quick_sort",
        title="In-Place Partition Sort — Quick Sort",
        difficulty="medium",
        description="Sort `arr` in ascending order using Quick Sort partitioning around a pivot.",
        constraints=["0 <= len(arr) <= 5*10^4"],
        hints=["Partition elements <= pivot to the left, place pivot in its final slot, and recurse."],
        function_name="sort_array",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int[]",
        expected_output_format="Sorted integer list.",
        starter_code={
            "python": "def sort_array(arr: list[int]) -> list[int]:\n    return list(arr)\n",
            "javascript": "function sort_array(arr) {\n  return [...arr];\n}\n",
            "cpp": "vector<int> sort_array(vector<int> arr) {\n    return arr;\n}\n",
            "java": "public static int[] sort_array(int[] arr) {\n    return arr;\n}\n",
        },
        public_cases=[{"input": {"arr": [10, 80, 30, 90, 40, 50, 70]}, "expected": [10, 30, 40, 50, 70, 80, 90], "explanation": "Sorted via pivot partitioning."}],
        hidden_cases=[{"input": {"arr": [9, 8, 7, 6]}, "expected": [6, 7, 8, 9]}, {"input": {"arr": [1]}, "expected": [1]}],
    ),
    _make_problem(
        problem_id="valid_parentheses_problem",
        topic_id="expression_evaluation",
        title="Valid Parentheses",
        difficulty="easy",
        description="Given a string `s` containing only `'('`, `')'`, `'{'`, `'}'`, `'['`, `']'`, return `True` if brackets close in valid LIFO order and `False` otherwise.",
        constraints=["0 <= len(s) <= 10^4"],
        hints=["Push opening brackets onto a stack; on closing brackets check top matches."],
        function_name="is_valid",
        param_names=["s"],
        param_types={"s": "str"},
        return_type="bool",
        expected_output_format="Boolean (true/false).",
        starter_code={
            "python": "def is_valid(s: str) -> bool:\n    return False\n",
            "javascript": "function is_valid(s) {\n  return false;\n}\n",
            "cpp": "bool is_valid(const string& s) {\n    return false;\n}\n",
            "java": "public static boolean is_valid(String s) {\n    return false;\n}\n",
        },
        public_cases=[
            {"input": {"s": "{[()]}"}, "expected": True, "explanation": "Properly nested."},
            {"input": {"s": "([)]"}, "expected": False, "explanation": "Interleaved mismatch."},
        ],
        hidden_cases=[
            {"input": {"s": ""}, "expected": True},
            {"input": {"s": "("}, "expected": False},
            {"input": {"s": "]"}, "expected": False},
        ],
    ),
    _make_problem(
        problem_id="dp_climbing_stairs_problem",
        topic_id="dp_1d",
        title="Climbing Stairs",
        difficulty="easy",
        description="You can climb 1 or 2 steps at a time. Given `n >= 0`, return the number of distinct ways to reach the top step `n`.",
        constraints=["0 <= n <= 45"],
        hints=["Base cases: dp[0] = 1, dp[1] = 1. Transition: dp[i] = dp[i-1] + dp[i-2]."],
        function_name="climb_stairs",
        param_names=["n"],
        param_types={"n": "int"},
        return_type="int",
        expected_output_format="Integer count of distinct ways.",
        starter_code={
            "python": "def climb_stairs(n: int) -> int:\n    return 0\n",
            "javascript": "function climb_stairs(n) {\n  return 0;\n}\n",
            "cpp": "int climb_stairs(int n) {\n    return 0;\n}\n",
            "java": "public static int climb_stairs(int n) {\n    return 0;\n}\n",
        },
        public_cases=[
            {"input": {"n": 5}, "expected": 8, "explanation": "dp = [1, 1, 2, 3, 5, 8]."},
            {"input": {"n": 2}, "expected": 2, "explanation": "1+1 or 2."},
        ],
        hidden_cases=[{"input": {"n": 1}, "expected": 1}, {"input": {"n": 10}, "expected": 89}],
    ),
    _make_problem(
        problem_id="dp_coin_change_problem",
        topic_id="coin_change",
        title="Coin Change — Minimum Coins",
        difficulty="medium",
        description="Given coin denominations `coins` and target `amount`, return the fewest number of coins needed to make `amount`, or `-1` if impossible.",
        constraints=["1 <= len(coins) <= 12", "0 <= amount <= 10^4"],
        hints=["Initialize `dp = [0] + [amount + 1] * amount` and update `dp[x] = min(dp[x], 1 + dp[x - c])`."],
        function_name="coin_change",
        param_names=["coins", "amount"],
        param_types={"coins": "int[]", "amount": "int"},
        return_type="int",
        expected_output_format="Minimum integer coin count or -1.",
        starter_code={
            "python": "def coin_change(coins: list[int], amount: int) -> int:\n    return -1\n",
            "javascript": "function coin_change(coins, amount) {\n  return -1;\n}\n",
            "cpp": "int coin_change(const vector<int>& coins, int amount) {\n    return -1;\n}\n",
            "java": "public static int coin_change(int[] coins, int amount) {\n    return -1;\n}\n",
        },
        public_cases=[
            {"input": {"coins": [1, 3, 4], "amount": 6}, "expected": 2, "explanation": "3 + 3 uses 2 coins."},
            {"input": {"coins": [2], "amount": 3}, "expected": -1, "explanation": "Impossible to form 3."},
        ],
        hidden_cases=[{"input": {"coins": [1, 2, 5], "amount": 11}, "expected": 3}, {"input": {"coins": [1], "amount": 0}, "expected": 0}],
    ),
    _make_problem(
        problem_id="dp_knapsack_problem",
        topic_id="knapsack",
        title="0/1 Knapsack Maximum Value",
        difficulty="medium",
        description="Given arrays `weights`, `values`, and integer `capacity`, return the maximum value obtainable taking each item at most once.",
        constraints=["0 <= len(weights) <= 100", "0 <= capacity <= 1000"],
        hints=["Use `dp[w] = max(dp[w], val + dp[w - wt])` iterating `w` backward from `capacity` down to `wt`."],
        function_name="knapsack_01",
        param_names=["weights", "values", "capacity"],
        param_types={"weights": "int[]", "values": "int[]", "capacity": "int"},
        return_type="int",
        expected_output_format="Integer maximum value.",
        starter_code={
            "python": "def knapsack_01(weights: list[int], values: list[int], capacity: int) -> int:\n    return 0\n",
            "javascript": "function knapsack_01(weights, values, capacity) {\n  return 0;\n}\n",
            "cpp": "int knapsack_01(const vector<int>& weights, const vector<int>& values, int capacity) {\n    return 0;\n}\n",
            "java": "public static int knapsack_01(int[] weights, int[] values, int capacity) {\n    return 0;\n}\n",
        },
        public_cases=[{"input": {"weights": [1, 3, 4], "values": [15, 20, 30], "capacity": 4}, "expected": 35, "explanation": "Items 0 and 1 weigh 4 and yield 35."}],
        hidden_cases=[{"input": {"weights": [2, 3, 4, 5], "values": [3, 4, 5, 6], "capacity": 5}, "expected": 7}],
    ),
    _make_problem(
        problem_id="dp_unique_paths_problem",
        topic_id="dp_2d",
        title="Unique Paths in Grid",
        difficulty="medium",
        description="Return the number of unique paths from top-left `(0, 0)` to bottom-right `(rows - 1, cols - 1)` moving only right or down.",
        constraints=["1 <= rows, cols <= 30"],
        hints=["`dp[r][c] = dp[r - 1][c] + dp[r][c - 1]`, with top row and left column = 1."],
        function_name="unique_paths",
        param_names=["rows", "cols"],
        param_types={"rows": "int", "cols": "int"},
        return_type="int",
        expected_output_format="Integer path count.",
        starter_code={
            "python": "def unique_paths(rows: int, cols: int) -> int:\n    return 0\n",
            "javascript": "function unique_paths(rows, cols) {\n  return 0;\n}\n",
            "cpp": "int unique_paths(int rows, int cols) {\n    return 0;\n}\n",
            "java": "public static int unique_paths(int rows, int cols) {\n    return 0;\n}\n",
        },
        public_cases=[{"input": {"rows": 3, "cols": 3}, "expected": 6, "explanation": "6 distinct paths."}],
        hidden_cases=[{"input": {"rows": 3, "cols": 7}, "expected": 28}, {"input": {"rows": 1, "cols": 5}, "expected": 1}],
    ),
    _make_problem(
        problem_id="hash_map_two_sum",
        topic_id="hash_maps",
        title="Two Sum (Unsorted Array)",
        difficulty="easy",
        description="Given an unsorted array `arr` and `target`, return indices `[i, j]` (`i < j`) summing to `target` in O(n) average time.",
        constraints=["2 <= len(arr) <= 10^5"],
        hints=["Store seen numbers -> index in a dictionary and look up `target - arr[i]` before inserting."],
        function_name="two_sum",
        param_names=["arr", "target"],
        param_types={"arr": "int[]", "target": "int"},
        return_type="int[]",
        expected_output_format="Pair of 0-based indices [i, j].",
        starter_code={
            "python": "def two_sum(arr: list[int], target: int) -> list[int]:\n    return []\n",
            "javascript": "function two_sum(arr, target) {\n  return [];\n}\n",
            "cpp": "vector<int> two_sum(const vector<int>& arr, int target) {\n    return {};\n}\n",
            "java": "public static int[] two_sum(int[] arr, int target) {\n    return new int[]{};\n}\n",
        },
        public_cases=[{"input": {"arr": [2, 7, 11, 15], "target": 9}, "expected": [0, 1], "explanation": "2 + 7 = 9."}],
        hidden_cases=[{"input": {"arr": [3, 2, 4], "target": 6}, "expected": [1, 2]}, {"input": {"arr": [3, 3], "target": 6}, "expected": [0, 1]}],
    ),
    _make_problem(
        problem_id="kadane_max_subarray",
        topic_id="kadanes_algorithm",
        title="Maximum Subarray Sum (Kadane)",
        difficulty="medium",
        description="Given non-empty integer array `arr`, return the maximum sum of any contiguous non-empty subarray in O(n) time.",
        constraints=["1 <= len(arr) <= 10^5"],
        hints=["Track `curr = max(x, curr + x)` and `best = max(best, curr)`, starting both at `arr[0]`."],
        function_name="max_subarray",
        param_names=["arr"],
        param_types={"arr": "int[]"},
        return_type="int",
        expected_output_format="Integer maximum contiguous subarray sum.",
        starter_code={
            "python": "def max_subarray(arr: list[int]) -> int:\n    return 0\n",
            "javascript": "function max_subarray(arr) {\n  return 0;\n}\n",
            "cpp": "int max_subarray(const vector<int>& arr) {\n    return 0;\n}\n",
            "java": "public static int max_subarray(int[] arr) {\n    return 0;\n}\n",
        },
        public_cases=[{"input": {"arr": [-2, 1, -3, 4, -1, 2, 1, -5, 4]}, "expected": 6, "explanation": "[4, -1, 2, 1] sums to 6."}],
        hidden_cases=[{"input": {"arr": [-5, -2, -8]}, "expected": -2}, {"input": {"arr": [1]}, "expected": 1}],
    ),
    _make_problem(
        problem_id="recursion_factorial",
        topic_id="recursion",
        title="Recursive Factorial",
        difficulty="easy",
        description="Compute `n!` recursively using an explicit base case for `n <= 1`.",
        constraints=["0 <= n <= 12"],
        hints=["Base case: return 1 when n <= 1; recursive step: return n * factorial(n - 1)."],
        function_name="factorial",
        param_names=["n"],
        param_types={"n": "int"},
        return_type="int",
        expected_output_format="Integer factorial n!.",
        starter_code={
            "python": "def factorial(n: int) -> int:\n    return 1\n",
            "javascript": "function factorial(n) {\n  return 1;\n}\n",
            "cpp": "int factorial(int n) {\n    return 1;\n}\n",
            "java": "public static int factorial(int n) {\n    return 1;\n}\n",
        },
        public_cases=[{"input": {"n": 4}, "expected": 24, "explanation": "4 * 3 * 2 * 1 = 24."}],
        hidden_cases=[{"input": {"n": 0}, "expected": 1}, {"input": {"n": 6}, "expected": 720}],
    ),
]


def _build_remaining_practice_problems() -> list[dict[str, Any]]:
    """Ensure every topic with has_practice=True has at least one curated executable problem."""
    existing_topics = {p["topic_id"] for p in PROBLEMS}
    extra: list[dict[str, Any]] = []

    templates: dict[str, dict[str, Any]] = {
        "arrays": {
            "title": "Reverse Array In-Place",
            "difficulty": "easy",
            "description": "Return the elements of `arr` in reversed order.",
            "constraints": ["0 <= len(arr) <= 10^4"],
            "hints": ["Use two indices starting at 0 and len(arr) - 1."],
            "function_name": "reverse_arr",
            "param_names": ["arr"],
            "param_types": {"arr": "int[]"},
            "return_type": "int[]",
            "expected_output_format": "Reversed integer list.",
            "starter_code": {
                "python": "def reverse_arr(arr: list[int]) -> list[int]:\n    return list(arr)\n",
                "javascript": "function reverse_arr(arr) {\n  return [...arr];\n}\n",
                "cpp": "vector<int> reverse_arr(vector<int> arr) {\n    return arr;\n}\n",
                "java": "public static int[] reverse_arr(int[] arr) {\n    return arr;\n}\n",
            },
            "public_cases": [{"input": {"arr": [1, 2, 3, 4]}, "expected": [4, 3, 2, 1], "explanation": "Reversed order."}],
            "hidden_cases": [{"input": {"arr": []}, "expected": []}, {"input": {"arr": [9]}, "expected": [9]}],
        },
        "prefix_sums": {
            "title": "Build Running Prefix Sums",
            "difficulty": "easy",
            "description": "Given `arr`, return the running sum array where `out[i] = sum(arr[0..i])`.",
            "constraints": ["0 <= len(arr) <= 10^4"],
            "hints": ["Accumulate `total += x` as you iterate left to right."],
            "function_name": "running_sum",
            "param_names": ["arr"],
            "param_types": {"arr": "int[]"},
            "return_type": "int[]",
            "expected_output_format": "List of cumulative sums.",
            "starter_code": {
                "python": "def running_sum(arr: list[int]) -> list[int]:\n    return []\n",
                "javascript": "function running_sum(arr) {\n  return [];\n}\n",
                "cpp": "vector<int> running_sum(const vector<int>& arr) {\n    return {};\n}\n",
                "java": "public static int[] running_sum(int[] arr) {\n    return new int[]{};\n}\n",
            },
            "public_cases": [{"input": {"arr": [2, 4, 6, 8]}, "expected": [2, 6, 12, 20], "explanation": "Cumulative sums."}],
            "hidden_cases": [{"input": {"arr": [1, 1, 1, 1]}, "expected": [1, 2, 3, 4]}],
        },
        "binary_search_on_answer": {
            "title": "Minimum Ship Capacity Within D Days",
            "difficulty": "medium",
            "description": "Given package `weights` in order and `days`, find the minimum ship capacity to ship all packages within `days` days.",
            "constraints": ["1 <= days <= len(weights) <= 10^4"],
            "hints": ["Search capacity in `[max(weights), sum(weights)]` using Binary Search."],
            "function_name": "ship_within_days",
            "param_names": ["weights", "days"],
            "param_types": {"weights": "int[]", "days": "int"},
            "return_type": "int",
            "expected_output_format": "Minimum integer capacity.",
            "starter_code": {
                "python": "def ship_within_days(weights: list[int], days: int) -> int:\n    return 0\n",
                "javascript": "function ship_within_days(weights, days) {\n  return 0;\n}\n",
                "cpp": "int ship_within_days(const vector<int>& weights, int days) {\n    return 0;\n}\n",
                "java": "public static int ship_within_days(int[] weights, int days) {\n    return 0;\n}\n",
            },
            "public_cases": [{"input": {"weights": [1, 2, 3, 4, 5], "days": 3}, "expected": 6, "explanation": "[1,2,3], [4], [5] -> capacity 6."}],
            "hidden_cases": [{"input": {"weights": [3, 2, 2, 4, 1, 4], "days": 3}, "expected": 6}],
        },
        "search_rotated_sorted_array": {
            "title": "Search in Rotated Sorted Array",
            "difficulty": "medium",
            "description": "Return the index of `target` in a rotated sorted array `arr` of distinct integers, or `-1` if absent.",
            "constraints": ["1 <= len(arr) <= 10^4"],
            "hints": ["Check `arr[low] <= arr[mid]` to identify which half is strictly sorted."],
            "function_name": "search_rotated",
            "param_names": ["arr", "target"],
            "param_types": {"arr": "int[]", "target": "int"},
            "return_type": "int",
            "expected_output_format": "Index or -1.",
            "starter_code": {
                "python": "def search_rotated(arr: list[int], target: int) -> int:\n    return -1\n",
                "javascript": "function search_rotated(arr, target) {\n  return -1;\n}\n",
                "cpp": "int search_rotated(const vector<int>& arr, int target) {\n    return -1;\n}\n",
                "java": "public static int search_rotated(int[] arr, int target) {\n    return -1;\n}\n",
            },
            "public_cases": [{"input": {"arr": [4, 5, 6, 7, 0, 1, 2], "target": 0}, "expected": 4, "explanation": "0 is at index 4."}],
            "hidden_cases": [{"input": {"arr": [4, 5, 6, 7, 0, 1, 2], "target": 3}, "expected": -1}],
        },
        "hash_tables": {
            "title": "Contains Duplicate",
            "difficulty": "easy",
            "description": "Return `True` if any integer appears at least twice in `arr`, else `False`.",
            "constraints": ["0 <= len(arr) <= 10^5"],
            "hints": ["Insert seen values into a hash set and check membership in O(1)."],
            "function_name": "contains_duplicate",
            "param_names": ["arr"],
            "param_types": {"arr": "int[]"},
            "return_type": "bool",
            "expected_output_format": "Boolean true/false.",
            "starter_code": {
                "python": "def contains_duplicate(arr: list[int]) -> bool:\n    return False\n",
                "javascript": "function contains_duplicate(arr) {\n  return false;\n}\n",
                "cpp": "bool contains_duplicate(const vector<int>& arr) {\n    return false;\n}\n",
                "java": "public static boolean contains_duplicate(int[] arr) {\n    return false;\n}\n",
            },
            "public_cases": [{"input": {"arr": [1, 2, 3, 1]}, "expected": True, "explanation": "1 repeats."}],
            "hidden_cases": [{"input": {"arr": [1, 2, 3, 4]}, "expected": False}],
        },
        "stacks": {
            "title": "Evaluate Reverse Polish Notation",
            "difficulty": "medium",
            "description": "Evaluate a list of RPN tokens (`['2', '1', '+', '3', '*']`) using a stack and return the integer result.",
            "constraints": ["Valid RPN expression"],
            "hints": ["Push numbers; on operators pop two operands and push `b op a`."],
            "function_name": "eval_rpn",
            "param_names": ["tokens"],
            "param_types": {"tokens": "str[]"},
            "return_type": "int",
            "expected_output_format": "Integer result.",
            "starter_code": {
                "python": "def eval_rpn(tokens: list[str]) -> int:\n    return 0\n",
                "javascript": "function eval_rpn(tokens) {\n  return 0;\n}\n",
                "cpp": "int eval_rpn(const vector<string>& tokens) {\n    return 0;\n}\n",
                "java": "public static int eval_rpn(String[] tokens) {\n    return 0;\n}\n",
            },
            "public_cases": [{"input": {"tokens": ["2", "1", "+", "3", "*"]}, "expected": 9, "explanation": "(2 + 1) * 3 = 9."}],
            "hidden_cases": [{"input": {"tokens": ["4", "13", "5", "/", "+"]}, "expected": 6}],
        },
        "queues": {
            "title": "Recent Counter in 3000ms Window",
            "difficulty": "easy",
            "description": "Given strictly increasing ping timestamps `times`, return for each timestamp how many pings occurred in `[t - 3000, t]` using a FIFO queue.",
            "constraints": ["1 <= len(times) <= 10^4", "times strictly increasing"],
            "hints": ["Enqueue each timestamp and pop from the front while `q[0] < t - 3000`."],
            "function_name": "recent_pings",
            "param_names": ["times"],
            "param_types": {"times": "int[]"},
            "return_type": "int[]",
            "expected_output_format": "List of active counts at each ping.",
            "starter_code": {
                "python": "from collections import deque\ndef recent_pings(times: list[int]) -> list[int]:\n    return []\n",
                "javascript": "function recent_pings(times) {\n  return [];\n}\n",
                "cpp": "vector<int> recent_pings(const vector<int>& times) {\n    return {};\n}\n",
                "java": "public static int[] recent_pings(int[] times) {\n    return new int[]{};\n}\n",
            },
            "public_cases": [{"input": {"times": [1, 100, 3001, 3002]}, "expected": [1, 2, 3, 3], "explanation": "At 3002, timestamp 1 expires."}],
            "hidden_cases": [{"input": {"times": [10, 20, 30]}, "expected": [1, 2, 3]}],
        },
        "singly_linked_lists": {
            "title": "Sum Values in Array-Backed Linked Sequence",
            "difficulty": "easy",
            "description": "Given node values `values` and `next_ptrs` (`-1` terminates), starting at `head_idx = 0`, return the values visited in traversal order.",
            "constraints": ["0 <= len(values) <= 10^4"],
            "hints": ["Follow `curr = next_ptrs[curr]` until `curr == -1`."],
            "function_name": "traverse_links",
            "param_names": ["values", "next_ptrs"],
            "param_types": {"values": "int[]", "next_ptrs": "int[]"},
            "return_type": "int[]",
            "expected_output_format": "List of visited node values.",
            "starter_code": {
                "python": "def traverse_links(values: list[int], next_ptrs: list[int]) -> list[int]:\n    return []\n",
                "javascript": "function traverse_links(values, next_ptrs) {\n  return [];\n}\n",
                "cpp": "vector<int> traverse_links(const vector<int>& values, const vector<int>& next_ptrs) {\n    return {};\n}\n",
                "java": "public static int[] traverse_links(int[] values, int[] next_ptrs) {\n    return new int[]{};\n}\n",
            },
            "public_cases": [{"input": {"values": [10, 30, 20], "next_ptrs": [2, -1, 1]}, "expected": [10, 20, 30], "explanation": "Follow indices 0 -> 2 -> 1."}],
            "hidden_cases": [{"input": {"values": [], "next_ptrs": []}, "expected": []}],
        },
        "linked_list_insertion_deletion": {
            "title": "Remove All Target Values",
            "difficulty": "easy",
            "description": "Given a list representation `values`, return a new list with all occurrences of `target` removed while keeping relative order.",
            "constraints": ["0 <= len(values) <= 10^4"],
            "hints": ["Simulate a dummy-head scan skipping nodes where `val == target`."],
            "function_name": "remove_elements",
            "param_names": ["values", "target"],
            "param_types": {"values": "int[]", "target": "int"},
            "return_type": "int[]",
            "expected_output_format": "Filtered list.",
            "starter_code": {
                "python": "def remove_elements(values: list[int], target: int) -> list[int]:\n    return []\n",
                "javascript": "function remove_elements(values, target) {\n  return [];\n}\n",
                "cpp": "vector<int> remove_elements(const vector<int>& values, int target) {\n    return {};\n}\n",
                "java": "public static int[] remove_elements(int[] values, int target) {\n    return new int[]{};\n}\n",
            },
            "public_cases": [{"input": {"values": [1, 2, 6, 3, 4, 5, 6], "target": 6}, "expected": [1, 2, 3, 4, 5], "explanation": "Removed both 6s."}],
            "hidden_cases": [{"input": {"values": [7, 7], "target": 7}, "expected": []}],
        },
        "linked_list_reversal": {
            "title": "Reverse Linked List Values",
            "difficulty": "easy",
            "description": "Reverse the linked sequence `values` (build linked nodes internally or pointer-reverse) and return the reversed sequence.",
            "constraints": ["0 <= len(values) <= 10^4"],
            "hints": ["Track `prev`, `curr`, and save `nxt = curr.next` before flipping."],
            "function_name": "reverse_values",
            "param_names": ["values"],
            "param_types": {"values": "int[]"},
            "return_type": "int[]",
            "expected_output_format": "Reversed sequence.",
            "starter_code": {
                "python": "def reverse_values(values: list[int]) -> list[int]:\n    return []\n",
                "javascript": "function reverse_values(values) {\n  return [];\n}\n",
                "cpp": "vector<int> reverse_values(const vector<int>& values) {\n    return {};\n}\n",
                "java": "public static int[] reverse_values(int[] values) {\n    return new int[]{};\n}\n",
            },
            "public_cases": [{"input": {"values": [1, 2, 3, 4]}, "expected": [4, 3, 2, 1], "explanation": "Reversed sequence."}],
            "hidden_cases": [{"input": {"values": []}, "expected": []}, {"input": {"values": [5]}, "expected": [5]}],
        },
    }

    # For remaining tree/graph/greedy/backtracking/trie/dsu topics, create concise tailored problems
    generic_specs: dict[str, tuple[str, str, str, str, list[str], dict[str, str], dict[str, str], list[dict[str, Any]], list[dict[str, Any]]]] = {
        "preorder_traversal": (
            "Binary Tree Preorder Traversal (Level Array)",
            "easy",
            "Given a complete binary tree stored in level-order array `tree` (where `-1` marks null), return its Preorder traversal (`Root -> Left -> Right`).",
            "preorder_tree",
            ["tree"],
            {"tree": "int[]"},
            "int[]",
            [{"input": {"tree": [10, 5, 15, 2, 7, 12, 20]}, "expected": [10, 5, 2, 7, 15, 12, 20]}],
            [{"input": {"tree": [1, -1, 2]}, "expected": [1, 2]}],
        ),
        "inorder_traversal": (
            "Binary Tree Inorder Traversal (Level Array)",
            "easy",
            "Given a binary tree stored in level-order array `tree` (`-1` marks null), return its Inorder traversal (`Left -> Root -> Right`).",
            "inorder_tree",
            ["tree"],
            {"tree": "int[]"},
            "int[]",
            [{"input": {"tree": [10, 5, 15, 2, 7, 12, 20]}, "expected": [2, 5, 7, 10, 12, 15, 20]}],
            [{"input": {"tree": [1, -1, 2]}, "expected": [1, 2]}],
        ),
        "postorder_traversal": (
            "Binary Tree Postorder Traversal (Level Array)",
            "easy",
            "Given a binary tree stored in level-order array `tree` (`-1` marks null), return its Postorder traversal (`Left -> Right -> Root`).",
            "postorder_tree",
            ["tree"],
            {"tree": "int[]"},
            "int[]",
            [{"input": {"tree": [10, 5, 15, 2, 7, 12, 20]}, "expected": [2, 7, 5, 12, 20, 15, 10]}],
            [{"input": {"tree": [1, -1, 2]}, "expected": [2, 1]}],
        ),
        "level_order_traversal": (
            "Binary Tree Level Order Values",
            "easy",
            "Given a binary tree in array `tree` (`-1` marks null), return non-null node values in level-order BFS sequence.",
            "level_order_flat",
            ["tree"],
            {"tree": "int[]"},
            "int[]",
            [{"input": {"tree": [10, 5, 15, 2, -1, 12, 20]}, "expected": [10, 5, 15, 2, 12, 20]}],
            [{"input": {"tree": []}, "expected": []}],
        ),
        "binary_search_trees": (
            "Validate Sorted BST Inorder Sequence",
            "medium",
            "Given an inorder traversal `vals` of a binary tree, return `True` if it represents a strictly valid BST (`vals[i] < vals[i+1]`).",
            "is_strictly_sorted",
            ["vals"],
            {"vals": "int[]"},
            "bool",
            [{"input": {"vals": [2, 5, 7, 10, 12, 15, 20]}, "expected": True}],
            [{"input": {"vals": [2, 5, 5, 10]}, "expected": False}],
        ),
        "min_heap": (
            "Kth Largest Element Using Min Heap",
            "medium",
            "Return the `k`-th largest element in `arr` (1-indexed).",
            "kth_largest",
            ["arr", "k"],
            {"arr": "int[]", "k": "int"},
            "int",
            [{"input": {"arr": [3, 2, 1, 5, 6, 4], "k": 2}, "expected": 5}],
            [{"input": {"arr": [3, 2, 3, 1, 2, 4, 5, 5, 6], "k": 4}, "expected": 4}],
        ),
        "graph_bfs": (
            "Shortest Path Hops in Unweighted Graph",
            "medium",
            "Given `n` vertices `0..n-1` and undirected edges `edges`, return shortest hop count from `src` to `dst` using BFS, or `-1` if unreachable.",
            "shortest_hops",
            ["n", "edges", "src", "dst"],
            {"n": "int", "edges": "int[][]", "src": "int", "dst": "int"},
            "int",
            [{"input": {"n": 6, "edges": [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 5]], "src": 0, "dst": 5}, "expected": 2}],
            [{"input": {"n": 4, "edges": [[0, 1]], "src": 0, "dst": 3}, "expected": -1}],
        ),
        "graph_dfs": (
            "Count Reachable Vertices via DFS",
            "medium",
            "Given `n` vertices `0..n-1`, undirected edges `edges`, and `start`, return the number of vertices reachable from `start`.",
            "count_reachable",
            ["n", "edges", "start"],
            {"n": "int", "edges": "int[][]", "start": "int"},
            "int",
            [{"input": {"n": 5, "edges": [[0, 1], [1, 2], [3, 4]], "start": 0}, "expected": 3}],
            [{"input": {"n": 4, "edges": [], "start": 2}, "expected": 1}],
        ),
        "topological_sorting": (
            "Course Schedule Feasibility (Cycle Check)",
            "medium",
            "Given `num_courses` and directed prerequisites `[course, prereq]`, return `True` if all courses can be finished (DAG, no cycle).",
            "can_finish",
            ["num_courses", "prereqs"],
            {"num_courses": "int", "prereqs": "int[][]"},
            "bool",
            [{"input": {"num_courses": 4, "prereqs": [[1, 0], [2, 1], [3, 2]]}, "expected": True}],
            [{"input": {"num_courses": 2, "prereqs": [[1, 0], [0, 1]]}, "expected": False}],
        ),
        "dijkstras_algorithm": (
            "Shortest Weighted Distance (Dijkstra)",
            "medium",
            "Given `n` nodes `0..n-1`, directed weighted edges `[u, v, w]` (`w >= 0`), and `src`/`dst`, return minimum cost from `src` to `dst`, or `-1`.",
            "shortest_weighted",
            ["n", "edges", "src", "dst"],
            {"n": "int", "edges": "int[][]", "src": "int", "dst": "int"},
            "int",
            [{"input": {"n": 4, "edges": [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 1]], "src": 0, "dst": 3}, "expected": 4}],
            [{"input": {"n": 3, "edges": [[0, 1, 5]], "src": 0, "dst": 2}, "expected": -1}],
        ),
        "activity_selection": (
            "Maximum Non-Overlapping Intervals",
            "medium",
            "Given intervals `[start, end]`, return the maximum count of non-overlapping intervals (`end1 <= start2`).",
            "max_activities",
            ["intervals"],
            {"intervals": "int[][]"},
            "int",
            [{"input": {"intervals": [[1, 4], [2, 3], [3, 5], [0, 6]]}, "expected": 2}],
            [{"input": {"intervals": [[1, 2], [2, 3], [3, 4]]}, "expected": 3}],
        ),
        "permutations": (
            "Count Distinct Permutations",
            "medium",
            "Given distinct integers `nums`, return all permutations sorted lexicographically (or count—here return sorted list of permutations).",
            "permute_sorted",
            ["nums"],
            {"nums": "int[]"},
            "int[][]",
            [{"input": {"nums": [1, 2]}, "expected": [[1, 2], [2, 1]]}],
            [{"input": {"nums": [1, 2, 3]}, "expected": [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]}],
        ),
        "subsets": (
            "Count Subsets Summing to Target",
            "medium",
            "Given positive integers `nums` and `target`, return how many subsets sum exactly to `target`.",
            "count_subset_sum",
            ["nums", "target"],
            {"nums": "int[]", "target": "int"},
            "int",
            [{"input": {"nums": [1, 2, 3], "target": 3}, "expected": 2}],
            [{"input": {"nums": [2, 3, 5, 6, 8, 10], "target": 10}, "expected": 3}],
        ),
        "trie": (
            "Count Words Matching Prefix",
            "medium",
            "Given a list of `words` and a `prefix`, return how many words start with `prefix`.",
            "count_prefix",
            ["words", "prefix"],
            {"words": "str[]", "prefix": "str"},
            "int",
            [{"input": {"words": ["apple", "app", "apricot", "banana"], "prefix": "ap"}, "expected": 3}],
            [{"input": {"words": ["cat", "dog"], "prefix": "z"}, "expected": 0}],
        ),
        "disjoint_set_union": (
            "Count Connected Components via DSU",
            "medium",
            "Given `n` nodes `0..n-1` and undirected edges `edges`, return the number of connected components using Union-Find.",
            "count_components",
            ["n", "edges"],
            {"n": "int", "edges": "int[][]"},
            "int",
            [{"input": {"n": 5, "edges": [[0, 1], [1, 2], [3, 4]]}, "expected": 2}],
            [{"input": {"n": 4, "edges": [[0, 1], [1, 2], [2, 3]]}, "expected": 1}],
        ),
    }

    for tid, spec in templates.items():
        if tid in existing_topics:
            continue
        extra.append(_make_problem(problem_id=f"{tid}_practice", topic_id=tid, **spec))

    type_map_cpp = {
        "int": "int",
        "bool": "bool",
        "str": "const string&",
        "int[]": "const vector<int>&",
        "str[]": "const vector<string>&",
        "int[][]": "const vector<vector<int>>&",
    }
    type_ret_cpp = {"int": "int", "bool": "bool", "int[]": "vector<int>", "int[][]": "vector<vector<int>>"}
    type_map_java = {
        "int": "int",
        "bool": "boolean",
        "str": "String",
        "int[]": "int[]",
        "str[]": "String[]",
        "int[][]": "int[][]",
    }
    type_ret_java = {"int": "int", "bool": "boolean", "int[]": "int[]", "int[][]": "int[][]"}
    default_ret_py = {"int": "0", "bool": "False", "int[]": "[]", "int[][]": "[]"}
    default_ret_js = {"int": "0", "bool": "false", "int[]": "[]", "int[][]": "[]"}
    default_ret_cpp = {"int": "0", "bool": "false", "int[]": "{}", "int[][]": "{}"}
    default_ret_java = {"int": "0", "bool": "false", "int[]": "new int[]{}", "int[][]": "new int[][]{}"}

    for tid, (title, diff, desc, fn, pnames, ptypes, rtype, pub, hid) in generic_specs.items():
        if tid in existing_topics:
            continue
        py_params = ", ".join(pnames)
        cpp_params = ", ".join(f"{type_map_cpp[ptypes[p]]} {p}" for p in pnames)
        java_params = ", ".join(f"{type_map_java[ptypes[p]]} {p}" for p in pnames)
        extra.append(
            _make_problem(
                problem_id=f"{tid}_practice",
                topic_id=tid,
                title=title,
                difficulty=diff,
                description=desc,
                constraints=["Inputs follow standard bounds for this topic."],
                hints=[f"Apply the core algorithm from the {tid.replace('_', ' ')} lesson."],
                function_name=fn,
                param_names=pnames,
                param_types=ptypes,
                return_type=rtype,
                expected_output_format=f"Return type: {rtype}",
                starter_code={
                    "python": f"def {fn}({py_params}):\n    return {default_ret_py[rtype]}\n",
                    "javascript": f"function {fn}({py_params}) {{\n  return {default_ret_js[rtype]};\n}}\n",
                    "cpp": f"{type_ret_cpp[rtype]} {fn}({cpp_params}) {{\n    return {default_ret_cpp[rtype]};\n}}\n",
                    "java": f"public static {type_ret_java[rtype]} {fn}({java_params}) {{\n    return {default_ret_java[rtype]};\n}}\n",
                },
                public_cases=pub,
                hidden_cases=hid,
            )
        )

    # Verify any topic with has_practice=True is covered
    all_covered = existing_topics | {p["topic_id"] for p in extra}
    for t in TOPICS:
        if t.has_practice and t.topic_id not in all_covered:
            raise RuntimeError(f"Topic {t.topic_id} declares has_practice=True but has no seeded problem!")

    return extra


ALL_PROBLEMS: list[dict[str, Any]] = PROBLEMS + _build_remaining_practice_problems()
