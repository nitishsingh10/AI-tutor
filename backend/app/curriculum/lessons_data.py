"""Structured multi-section lesson definitions for full and guided DSA topics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.curriculum.catalog_data import TOPIC_BY_ID, TOPICS


@dataclass(frozen=True)
class TopicLessonSpec:
    what: str
    why_and_problem: str
    internals: str
    when_to_use: str
    complexity_detail: str
    common_mistakes: str
    application: str
    example: dict[str, Any]
    code_blocks: dict[str, str]
    knowledge_checks: list[dict[str, Any]]
    estimated_minutes: int = 20


LESSON_SPECS: dict[str, TopicLessonSpec] = {
    "binary_search": TopicLessonSpec(
        what=(
            "Binary Search is an efficient divide-and-conquer searching algorithm that locates a target value "
            "inside a sorted collection by repeatedly halving the active search interval."
        ),
        why_and_problem=(
            "Scanning an array linearly takes up to n comparisons—too slow when n reaches millions or billions "
            "(such as database index lookups, version-control bisecting, or search-space optimization). "
            "Binary Search exploits monotonic sorted order: comparing just the middle element lets us eliminate "
            "half of all remaining candidates in a single step, turning 1,000,000 checks into at most 20."
        ),
        internals=(
            "Maintain two inclusive zero-based boundary indices: `low = 0` and `high = len(arr) - 1`. "
            "While `low <= high`:\n"
            "1. Compute the middle index `mid = low + (high - low) // 2` (equivalent to `floor((low + high) / 2)`, without integer overflow in C++/Java).\n"
            "2. Inspect `arr[mid]`:\n"
            "   - If `arr[mid] == target`, return `mid`.\n"
            "   - If `arr[mid] < target`, every index `0..mid` is strictly too small (by sortedness), so discard the left half: `low = mid + 1`.\n"
            "   - If `arr[mid] > target`, every index `mid..high` is strictly too large, so discard the right half: `high = mid - 1`.\n"
            "3. When `low > high`, the search interval is empty and the target is not present (return `-1`)."
        ),
        when_to_use=(
            "Use Binary Search whenever the data is sorted (or a boolean condition is monotonic: false..false..true..true) "
            "and random O(1) index access is available. Avoid it on unsorted arrays (sorting costs O(n log n), slower than a single O(n) scan) "
            "or linked lists (no O(1) middle-index jump)."
        ),
        complexity_detail=(
            "- Best Case Time: O(1) when the very first middle element equals the target.\n"
            "- Average & Worst Case Time: O(log n) because the active range `high - low + 1` shrinks by at least half every iteration.\n"
            "- Auxiliary Space: O(1) for the iterative loop (`low`, `high`, `mid`), or O(log n) call-stack frames if implemented recursively."
        ),
        common_mistakes=(
            "1. Applying Binary Search to an unsorted array.\n"
            "2. Updating `low = mid` or `high = mid` instead of `mid + 1` / `mid - 1`, causing an infinite loop when `low == high` or `high == low + 1`.\n"
            "3. Using `while low < high` with standard `return -1`, accidentally skipping the single-element interval `low == high`.\n"
            "4. Confusing zero-based index `mid` with the stored element `arr[mid]`.\n"
            "5. Integer overflow in `(low + high) / 2` in 32-bit languages like C++ or Java instead of `low + (high - low) / 2`."
        ),
        application=(
            "Beyond exact key lookup, Binary Search powers `lower_bound` / `upper_bound` for duplicate ranges, "
            "searching rotated sorted arrays, 2D matrix lookups, and 'Binary Search on Answer' for capacity/scheduling optimization."
        ),
        example={
            "title": "Finding target 31 in [3, 8, 12, 17, 23, 31, 38, 42, 56]",
            "input": {"array": [3, 8, 12, 17, 23, 31, 38, 42, 56], "target": 31},
            "walkthrough_steps": [
                "Initialize low = 0, high = 8.",
                "Iteration 1: mid = floor((0 + 8) / 2) = 4 -> array[4] = 23 < 31. Discard left half: low = 5, high = 8.",
                "Iteration 2: mid = floor((5 + 8) / 2) = 6 -> array[6] = 38 > 31. Discard right half: low = 5, high = 5.",
                "Iteration 3: mid = floor((5 + 5) / 2) = 5 -> array[5] = 31 == 31. Target found at index 5 (3 middle elements inspected).",
            ],
            "output": "Index 5 (3 inspections)",
            "complexity_note": "3 comparisons instead of 6 in linear search (or 9 worst case).",
        },
        code_blocks={
            "python": (
                "def binary_search(arr: list[int], target: int) -> int:\n"
                "    low, high = 0, len(arr) - 1\n"
                "    while low <= high:\n"
                "        mid = low + (high - low) // 2\n"
                "        if arr[mid] == target:\n"
                "            return mid\n"
                "        if arr[mid] < target:\n"
                "            low = mid + 1\n"
                "        else:\n"
                "            high = mid - 1\n"
                "    return -1\n"
            ),
            "javascript": (
                "function binarySearch(arr, target) {\n"
                "  let low = 0, high = arr.length - 1;\n"
                "  while (low <= high) {\n"
                "    const mid = low + Math.floor((high - low) / 2);\n"
                "    if (arr[mid] === target) return mid;\n"
                "    if (arr[mid] < target) low = mid + 1;\n"
                "    else high = mid - 1;\n"
                "  }\n"
                "  return -1;\n"
                "}\n"
            ),
            "cpp": (
                "int binarySearch(const vector<int>& arr, int target) {\n"
                "    int low = 0, high = (int)arr.size() - 1;\n"
                "    while (low <= high) {\n"
                "        int mid = low + (high - low) / 2;\n"
                "        if (arr[mid] == target) return mid;\n"
                "        if (arr[mid] < target) low = mid + 1;\n"
                "        else high = mid - 1;\n"
                "    }\n"
                "    return -1;\n"
                "}\n"
            ),
            "java": (
                "static int binarySearch(int[] arr, int target) {\n"
                "    int low = 0, high = arr.length - 1;\n"
                "    while (low <= high) {\n"
                "        int mid = low + (high - low) / 2;\n"
                "        if (arr[mid] == target) return mid;\n"
                "        if (arr[mid] < target) low = mid + 1;\n"
                "        else high = mid - 1;\n"
                "    }\n"
                "    return -1;\n"
                "}\n"
            ),
        },
        knowledge_checks=[
            {
                "check_id": "bs_kc_1",
                "question": "Why does standard Binary Search fail if the input array is unsorted?",
                "question_type": "mcq",
                "options": [
                    "Because mid calculation only works on sorted numbers",
                    "Because comparing arr[mid] with target no longer guarantees which half can be safely discarded",
                    "Because arrays cannot be zero-indexed when unsorted",
                    "Because it increases auxiliary space to O(n)",
                ],
                "correct_answer": "Because comparing arr[mid] with target no longer guarantees which half can be safely discarded",
                "explanation": "Sorted order guarantees every element to the left of mid is <= arr[mid] and every element to the right is >= arr[mid].",
            },
            {
                "check_id": "bs_kc_2",
                "question": "For array [3, 8, 12, 17, 23, 31, 38, 42, 56] and target 31, what are low, high, and mid on Iteration 2?",
                "question_type": "trace",
                "options": [],
                "correct_answer": "low=5, high=8, mid=6",
                "explanation": "After Iteration 1 finds arr[4]=23 < 31, low becomes 5 while high remains 8. Thus mid = floor((5+8)/2) = 6.",
            },
            {
                "check_id": "bs_kc_3",
                "question": "What happens if you write `low = mid` instead of `low = mid + 1` in standard Binary Search?",
                "question_type": "short_answer",
                "options": [],
                "correct_answer": "It can enter an infinite loop when high == low + 1 or low == high and arr[mid] < target.",
                "explanation": "When low=5 and high=6, mid=5. Setting low=mid leaves low=5 and high=6 forever.",
            },
        ],
        estimated_minutes=30,
    ),
    "linear_search": TopicLessonSpec(
        what="Linear Search checks elements sequentially from index 0 to n - 1 until a match is found or the end is reached.",
        why_and_problem="When data is unsorted or accessed via sequential streams/linked lists, no structural invariant lets you skip elements. Linear Search provides a universal O(1)-space baseline.",
        internals="Loop index `i` from `0` to `len(arr) - 1`. At each step compare `arr[i] == target`; return `i` immediately on match, or return `-1` after the loop ends.",
        when_to_use="Use on small arrays (e.g. n < 32), unsorted collections searched once, or linked structures where random indexing is impossible.",
        complexity_detail="Best: O(1) (target at index 0). Average & Worst: O(n). Auxiliary Space: O(1).",
        common_mistakes="Sorting an unsorted array in O(n log n) just to run a single O(log n) Binary Search—one O(n) Linear Search is faster for a single lookup.",
        application="Used as the base case inside hybrid algorithms and as the benchmark to motivate Binary Search and Hashing.",
        example={
            "title": "Searching for 14 in [7, 2, 14, 9, 5]",
            "input": {"array": [7, 2, 14, 9, 5], "target": 14},
            "walkthrough_steps": ["i=0: 7 != 14", "i=1: 2 != 14", "i=2: 14 == 14 -> return index 2"],
            "output": "Index 2 (3 comparisons)",
            "complexity_note": "O(n) time, O(1) space.",
        },
        code_blocks={
            "python": "def linear_search(arr: list[int], target: int) -> int:\n    for i, val in enumerate(arr):\n        if val == target:\n            return i\n    return -1\n",
            "javascript": "function linearSearch(arr, target) {\n  for (let i = 0; i < arr.length; i++) {\n    if (arr[i] === target) return i;\n  }\n  return -1;\n}\n",
            "cpp": "int linearSearch(const vector<int>& arr, int target) {\n    for (int i = 0; i < (int)arr.size(); ++i)\n        if (arr[i] == target) return i;\n    return -1;\n}\n",
            "java": "static int linearSearch(int[] arr, int target) {\n    for (int i = 0; i < arr.length; i++)\n        if (arr[i] == target) return i;\n    return -1;\n}\n",
        },
        knowledge_checks=[
            {
                "check_id": "ls_kc_1",
                "question": "If you only need to search an unsorted 10,000-element array ONCE, which is faster overall?",
                "question_type": "mcq",
                "options": ["Sort first then Binary Search", "Linear Search directly", "Both take O(1)", "Recursion"],
                "correct_answer": "Linear Search directly",
                "explanation": "Linear Search is O(n), whereas sorting takes O(n log n) before Binary Search can even start.",
            }
        ],
        estimated_minutes=15,
    ),
    "lower_upper_bound": TopicLessonSpec(
        what="Lower Bound finds the first index where `arr[i] >= target`; Upper Bound finds the first index where `arr[i] > target`.",
        why_and_problem="Standard Binary Search returns any arbitrary occurrence when duplicates exist. Boundary problems—like finding the first/last position, insertion index, or frequency count—require converging on exact boundaries.",
        internals="Initialize `low = 0, high = len(arr)` (note `high = n` represents a valid end insertion index) and `ans = len(arr)`. When `arr[mid] >= target` (for lower bound), record `ans = mid` and continue narrowing left (`high = mid`) or use `low = 0, high = n - 1` updating `ans = mid; high = mid - 1`.",
        when_to_use="Whenever duplicates exist, you need insertion order, or you count occurrences via `upper_bound - lower_bound`.",
        complexity_detail="Time: O(log n) worst/avg/best (always runs until boundaries converge). Space: O(1).",
        common_mistakes="Returning immediately on `arr[mid] == target` (loses the leftmost/rightmost index) or setting `high = n - 1` without allowing insertion index `n`.",
        application="Range queries in sorted arrays, Patience Sorting for O(n log n) LIS, and Binary Search on Answer.",
        example={
            "title": "Lower Bound for target 4 in [1, 2, 4, 4, 4, 7, 9]",
            "input": {"array": [1, 2, 4, 4, 4, 7, 9], "target": 4},
            "walkthrough_steps": [
                "low=0, high=7 -> mid=3, arr[3]=4 >= 4 -> candidate=3, high=3",
                "low=0, high=3 -> mid=1, arr[1]=2 < 4 -> low=2",
                "low=2, high=3 -> mid=2, arr[2]=4 >= 4 -> candidate=2, high=2",
                "low == high == 2 -> stop, lower_bound is index 2.",
            ],
            "output": "Lower bound index = 2",
            "complexity_note": "O(log n) even when all elements are duplicates.",
        },
        code_blocks={
            "python": "def lower_bound(arr: list[int], target: int) -> int:\n    low, high = 0, len(arr)\n    while low < high:\n        mid = low + (high - low) // 2\n        if arr[mid] >= target:\n            high = mid\n        else:\n            low = mid + 1\n    return low\n",
            "javascript": "function lowerBound(arr, target) {\n  let low = 0, high = arr.length;\n  while (low < high) {\n    const mid = low + Math.floor((high - low) / 2);\n    if (arr[mid] >= target) high = mid;\n    else low = mid + 1;\n  }\n  return low;\n}\n",
            "cpp": "int lowerBound(const vector<int>& arr, int target) {\n    int low = 0, high = (int)arr.size();\n    while (low < high) {\n        int mid = low + (high - low) / 2;\n        if (arr[mid] >= target) high = mid;\n        else low = mid + 1;\n    }\n    return low;\n}\n",
            "java": "static int lowerBound(int[] arr, int target) {\n    int low = 0, high = arr.length;\n    while (low < high) {\n        int mid = low + (high - low) / 2;\n        if (arr[mid] >= target) high = mid;\n        else low = mid + 1;\n    }\n    return low;\n}\n",
        },
        knowledge_checks=[
            {
                "check_id": "lub_kc_1",
                "question": "How do you count occurrences of `x` in a sorted array using bounds?",
                "question_type": "mcq",
                "options": ["upper_bound(x) - lower_bound(x)", "lower_bound(x) - upper_bound(x)", "upper_bound(x) + lower_bound(x)", "binary_search(x)"],
                "correct_answer": "upper_bound(x) - lower_bound(x)",
                "explanation": "lower_bound gives the first index of x, upper_bound gives one past the last index of x.",
            }
        ],
        estimated_minutes=25,
    ),
}


def _default_lesson_for_topic(topic_id: str) -> TopicLessonSpec:
    """Build deterministic domain-specific lesson specs for remaining full/guided topics."""
    t = TOPIC_BY_ID[topic_id]
    from app.curriculum.extra_lessons import EXTRA_LESSON_SPECS

    if topic_id in EXTRA_LESSON_SPECS:
        return EXTRA_LESSON_SPECS[topic_id]

    title = t.title
    return TopicLessonSpec(
        what=f"{title} is a fundamental DSA concept: {t.summary}",
        why_and_problem=(
            f"Without {title}, solutions often rely on redundant brute-force work or fragile state handling. "
            f"{title} structures data and state transitions to meet predictable complexity guarantees."
        ),
        internals=(
            f"Identify the core invariant for {title}, initialize pointers/containers cleanly, execute each transition "
            "while preserving the invariant, and check termination and boundary inputs."
        ),
        when_to_use=f"Apply {title} when problem constraints match its time ({t.complexity_time}) and space ({t.complexity_space}) profile.",
        complexity_detail=f"Time Complexity: {t.complexity_time}\nSpace Complexity: {t.complexity_space}",
        common_mistakes=f"Skipping boundary cases (empty input, single element, duplicates) or breaking the core invariant of {title}.",
        application=f"Combine {title} with complexity analysis to solve interview and systems engineering problems cleanly.",
        example={
            "title": f"Worked Walkthrough — {title}",
            "input": {"topic": topic_id},
            "walkthrough_steps": [
                f"1. State the invariant for {title}.",
                "2. Initialize variables and walk through transitions on a small 4-6 item input.",
                f"3. Verify termination and confirm {t.complexity_time} time, {t.complexity_space} space.",
            ],
            "output": "Invariant preserved through termination",
            "complexity_note": f"{t.complexity_time} time · {t.complexity_space} space",
        },
        code_blocks={
            "python": f"# Reference pattern for {title}\ndef solve(data):\n    return data\n",
            "javascript": f"// Reference pattern for {title}\nfunction solve(data) {{\n  return data;\n}}\n",
        },
        knowledge_checks=[
            {
                "check_id": f"{topic_id}_kc_1",
                "question": f"What is the typical time complexity of {title}?",
                "question_type": "short_answer",
                "options": [],
                "correct_answer": t.complexity_time,
                "explanation": f"{title} achieves {t.complexity_time} time and {t.complexity_space} space.",
            }
        ],
        estimated_minutes=t.estimated_minutes,
    )


def build_all_lessons() -> list[dict[str, Any]]:
    """Build structured lesson records for all topics with has_lesson=True."""
    lessons: list[dict[str, Any]] = []
    for topic in TOPICS:
        if not topic.has_lesson:
            continue
        spec = LESSON_SPECS.get(topic.topic_id) or _default_lesson_for_topic(topic.topic_id)
        sections = [
            {"section_id": "what", "kind": "what", "title": f"What is {topic.title}?", "content": spec.what, "key_takeaways": [topic.summary]},
            {"section_id": "why", "kind": "why", "title": "Why It Exists & Problem Solved", "content": spec.why_and_problem, "key_takeaways": []},
            {"section_id": "internals", "kind": "internals", "title": "How It Works Internally", "content": spec.internals, "key_takeaways": []},
            {"section_id": "when_to_use", "kind": "when_to_use", "title": "When Should You Use It?", "content": spec.when_to_use, "key_takeaways": []},
            {"section_id": "complexity", "kind": "complexity", "title": "Time & Space Complexity", "content": spec.complexity_detail, "key_takeaways": [f"Time: {topic.complexity_time}", f"Space: {topic.complexity_space}"]},
            {"section_id": "common_mistakes", "kind": "common_mistakes", "title": "Common Mistakes & Misconceptions", "content": spec.common_mistakes, "key_takeaways": []},
            {"section_id": "application", "kind": "application", "title": "Applying It to DSA Problems", "content": spec.application, "key_takeaways": []},
        ]
        lessons.append(
            {
                "id": f"{topic.topic_id}_core",
                "topic_id": topic.topic_id,
                "title": f"{topic.title} — Complete Guide",
                "summary": topic.summary,
                "difficulty": topic.difficulty,
                "estimated_minutes": spec.estimated_minutes,
                "order_index": 1,
                "learning_objectives": list(topic.objectives),
                "sections": sections,
                "examples": [spec.example],
                "code_blocks": spec.code_blocks,
                "knowledge_checks": spec.knowledge_checks,
                "implementation_status": topic.implementation_status,
            }
        )
    return lessons
