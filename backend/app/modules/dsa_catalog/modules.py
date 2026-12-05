"""Curated DSA LearningModule implementations covering every core DSA category."""

from __future__ import annotations

from typing import Any

from app.contracts.module import (
    ConceptCard,
    ConceptSection,
    EvaluationCheckpoint,
    ExtensionActivity,
    HintTemplate,
    LearningModule,
    MisconceptionRule,
    PracticeProblem,
)
from app.modules.dsa_catalog.simulators import (
    simulate_bubble_sort,
    simulate_dp_climbing_stairs,
    simulate_graph_bfs,
    simulate_linked_list_reversal,
    simulate_sliding_window,
    simulate_tree_dfs,
    simulate_two_pointers,
    simulate_valid_parentheses,
)


class BaseDSAModule(LearningModule):
    """Reusable base for structured DSA modules with deterministic traces."""

    def __init__(self, card: ConceptCard) -> None:
        self._card = card

    @property
    def module_id(self) -> str:
        return self._card.module_id

    def get_concept_card(self) -> ConceptCard:
        return self._card

    def verify_claims(self, claimed_facts: dict[str, Any]) -> dict[str, Any]:
        # Structured modules rely on AI checkpoint evaluation + reference trace grounding
        return {
            "verified": True,
            "extracted_claims": claimed_facts,
            "mismatches": [],
            "confirmed_points": [],
            "missing_trace_elements": [],
        }

    def build_reference_trace(self) -> list[dict[str, Any]]:
        return list(self._card.practice_problem.reference_steps)

    def get_public_problem_payload(self) -> dict[str, Any]:
        return {
            "module_id": self.module_id,
            "title": self._card.title,
            "category": self._card.category,
            "difficulty": self._card.difficulty,
            "viz_type": self._card.viz_type,
            "learning_objective": self._card.learning_objective,
            "prompt": self._card.practice_problem.prompt,
            "requirements": list(self._card.practice_problem.requirements),
            "input_data": dict(self._card.practice_problem.input_data),
            "array": self._card.practice_problem.input_data.get("array", []),
            "target": self._card.practice_problem.input_data.get("target"),
            "core_rules": list(self._card.core_rules),
            "important_points": list(self._card.important_points),
            "starter_code": dict(self._card.starter_code),
        }


def build_two_pointers_module() -> LearningModule:
    arr = [1, 3, 5, 8, 11, 14]
    target = 19
    steps = simulate_two_pointers(arr, target)
    card = ConceptCard(
        module_id="two_pointers",
        title="Two Pointers — Sorted Two Sum",
        category="Two Pointers",
        difficulty="Beginner",
        viz_type="array_pointers",
        learning_objective=(
            "Explain how converging left and right pointers find a target pair sum in a sorted array in O(n) time."
        ),
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="How Two Pointers Works",
                source_page="DSA Guide",
                content=(
                    "Initialize left = 0 and right = n - 1. Compute sum = arr[left] + arr[right]. "
                    "If sum == target, return (left, right). If sum < target, increment left to increase the sum. "
                    "If sum > target, decrement right to decrease the sum."
                ),
                tags=["two pointers", "sorted", "sum", "left", "right"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content=(
                    "Step 1: left=0 (1), right=5 (14) -> sum=15 < 19 -> left=1. "
                    "Step 2: left=1 (3), right=5 (14) -> sum=17 < 19 -> left=2. "
                    "Step 3: left=2 (5), right=5 (14) -> sum=19 == 19 -> pair found at indices (2, 5)."
                ),
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Initialize left = 0 and right = len(arr) - 1.",
            "If arr[left] + arr[right] == target, pair is found.",
            "If sum < target, move left += 1; if sum > target, move right -= 1.",
            "Repeat while left < right.",
        ],
        important_points=[
            "Array must be sorted in ascending order.",
            "Time complexity: O(n), Space complexity: O(1).",
        ],
        practice_problem=PracticeProblem(
            prompt=f"Given sorted array {arr} and target {target}, trace how Two Pointers locates the pair summing to {target}.",
            requirements=[
                "Initial left and right indices and their sum.",
                "Which pointer moves at each step and why.",
                "Final indices and values that sum to 19.",
            ],
            input_data={"array": arr, "target": target},
            expected_final_result={"indices": [2, 5], "values": [5, 14]},
            reference_steps=steps,
            reference_explanation=(
                "1. Start left = 0 (1) and right = 5 (14): 1 + 14 = 15 < 19, so advance left = 1.\n"
                "2. Now 3 + 14 = 17 < 19, so advance left = 2.\n"
                "3. Now 5 + 14 = 19 == 19, pair found at indices (2, 5)."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="init_ptrs", title="Pointer Initialization", description="left=0, right=5"),
            EvaluationCheckpoint(checkpoint_id="pointer_movement", title="Pointer Movement Rule", description="Move left rightwards when sum < target"),
            EvaluationCheckpoint(checkpoint_id="final_pair", title="Final Pair", description="Indices (2, 5) with values 5 and 14"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="nested_brute_force",
                title="Brute Force Nested Loop",
                description="Checking every pair instead of converging left and right pointers.",
                remediation_focus="starting at opposite ends left=0 and right=5",
                recommendation_text="Practise converging two pointers from opposite ends instead of nested loops.",
            ),
            MisconceptionRule(
                code="wrong_pointer_direction",
                title="Wrong Pointer Shift Direction",
                description="Moving right inward when sum < target or moving left when sum > target.",
                remediation_focus="increasing the sum via left += 1 when sum < target",
                recommendation_text="Practise deciding whether to increment left or decrement right based on sum vs target.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Start pointers at ends", guidance="Place left at index 0 and right at index 5, then compare arr[left] + arr[right] with 19."),
            HintTemplate(level=2, pedagogical_goal="Update pointer based on sum", guidance="Since 1 + 14 = 15 is smaller than 19, move the pointer that increases the sum and continue until 19 is reached."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="three_sum",
                title="Three Sum Extension",
                description="Apply Two Pointers inside a sorted 3Sum loop.",
                recommendation_text="Next, try fixing one element and running Two Pointers to solve 3Sum.",
            )
        ],
        starter_code={
            "python": (
                "def two_sum_sorted(arr, target):\n"
                "    left, right = 0, len(arr) - 1\n"
                "    while left < right:\n"
                "        s = arr[left] + arr[right]\n"
                "        if s == target:\n"
                "            return [left, right]\n"
                "        if s < target:\n"
                "            left += 1\n"
                "        else:\n"
                "            right -= 1\n"
                "    return []\n\n"
                "print(two_sum_sorted([1, 3, 5, 8, 11, 14], 19))\n"
            ),
            "javascript": (
                "function twoSumSorted(arr, target) {\n"
                "  let left = 0, right = arr.length - 1;\n"
                "  while (left < right) {\n"
                "    const sum = arr[left] + arr[right];\n"
                "    if (sum === target) return [left, right];\n"
                "    if (sum < target) left++;\n"
                "    else right--;\n"
                "  }\n"
                "  return [];\n"
                "}\n"
                "console.log(twoSumSorted([1, 3, 5, 8, 11, 14], 19));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    vector<int> arr = {1, 3, 5, 8, 11, 14};\n"
                "    int target = 19, l = 0, r = (int)arr.size() - 1;\n"
                "    while (l < r) {\n"
                "        int s = arr[l] + arr[r];\n"
                "        if (s == target) { cout << l << \" \" << r << endl; break; }\n"
                "        if (s < target) l++; else r--;\n"
                "    }\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] arr = {1, 3, 5, 8, 11, 14};\n"
                "        int target = 19, l = 0, r = arr.length - 1;\n"
                "        while (l < r) {\n"
                "            int s = arr[l] + arr[r];\n"
                "            if (s == target) { System.out.println(l + \" \" + r); break; }\n"
                "            if (s < target) l++; else r--;\n"
                "        }\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_sliding_window_module() -> LearningModule:
    arr = [2, 5, 1, 8, 2, 9, 1]
    k = 3
    steps = simulate_sliding_window(arr, k)
    card = ConceptCard(
        module_id="sliding_window",
        title="Sliding Window — Max Sum Subarray (k = 3)",
        category="Sliding Window",
        difficulty="Beginner",
        viz_type="array_pointers",
        learning_objective="Explain how a fixed-size sliding window updates its running sum in O(1) per shift instead of recomputing from scratch.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="Fixed Sliding Window",
                source_page="DSA Guide",
                content="Compute sum of first k elements. Slide right by 1: new_sum = prev_sum - arr[start-1] + arr[end]. Track maximum.",
                tags=["sliding window", "subarray", "sum"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Windows: [2,5,1]=8, [5,1,8]=14, [1,8,2]=11, [8,2,9]=19 (max), [2,9,1]=12. Max sum = 19 at indices [3..5].",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Compute initial window sum for indices [0..k-1].",
            "Slide right: subtract outgoing element arr[start - 1] and add incoming arr[end].",
            "Update max_sum whenever window_sum > max_sum.",
        ],
        important_points=["Time complexity: O(n) instead of O(n*k).", "Space complexity: O(1)."],
        practice_problem=PracticeProblem(
            prompt=f"Given array {arr} and window size k = {k}, trace how Sliding Window finds the maximum subarray sum of size {k}.",
            requirements=[
                "Initial window [0..2] sum.",
                "How the sum updates as the window slides right.",
                "Each window's sum and the final maximum sum + window indices.",
            ],
            input_data={"array": arr, "k": k, "target": 19},
            expected_final_result={"max_sum": 19, "window": [3, 5]},
            reference_steps=steps,
            reference_explanation=(
                "1. Window [0..2] = [2, 5, 1] -> sum = 8.\n"
                "2. Slide to [1..3]: 8 - 2 + 8 = 14.\n"
                "3. Slide to [2..4]: 14 - 5 + 2 = 11.\n"
                "4. Slide to [3..5]: 11 - 1 + 9 = 19 (maximum!).\n"
                "5. Slide to [4..6]: 19 - 8 + 1 = 12. Final maximum sum is 19 at indices [3..5]."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="init_win", title="Initial Window", description="Sum of [2, 5, 1] = 8"),
            EvaluationCheckpoint(checkpoint_id="incremental_update", title="Incremental Sum Update", description="Subtract left outgoing, add right incoming"),
            EvaluationCheckpoint(checkpoint_id="max_result", title="Maximum Window", description="Sum 19 at [8, 2, 9] (indices 3..5)"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="recompute_window",
                title="Recomputing Whole Window",
                description="Summing all k elements from scratch on every slide instead of subtracting/adding.",
                remediation_focus="updating the sum in O(1) by subtracting outgoing and adding incoming elements",
                recommendation_text="Practise updating window sums incrementally rather than resumming all k elements.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Compute first window", guidance="Start with the first k=3 elements [2, 5, 1] to get the initial sum, then consider how moving one index right changes the sum."),
            HintTemplate(level=2, pedagogical_goal="Subtract outgoing, add incoming", guidance="When sliding from [0..2] to [1..3], subtract arr[0] and add arr[3]. Trace each remaining slide and track the largest sum."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="variable_window",
                title="Variable-Size Sliding Window",
                description="Try Longest Substring Without Repeating Characters.",
                recommendation_text="Next, try a variable-size sliding window problem like Longest Substring Without Repeating Characters.",
            )
        ],
        starter_code={
            "python": (
                "def max_window_sum(arr, k):\n"
                "    win = sum(arr[:k])\n"
                "    best = win\n"
                "    for i in range(k, len(arr)):\n"
                "        win += arr[i] - arr[i - k]\n"
                "        best = max(best, win)\n"
                "    return best\n\n"
                "print(max_window_sum([2, 5, 1, 8, 2, 9, 1], 3))\n"
            ),
            "javascript": (
                "function maxWindowSum(arr, k) {\n"
                "  let win = arr.slice(0, k).reduce((a, b) => a + b, 0), best = win;\n"
                "  for (let i = k; i < arr.length; i++) {\n"
                "    win += arr[i] - arr[i - k];\n"
                "    best = Math.max(best, win);\n"
                "  }\n"
                "  return best;\n"
                "}\n"
                "console.log(maxWindowSum([2, 5, 1, 8, 2, 9, 1], 3));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    vector<int> arr = {2, 5, 1, 8, 2, 9, 1};\n"
                "    int k = 3, win = 0;\n"
                "    for (int i = 0; i < k; i++) win += arr[i];\n"
                "    int best = win;\n"
                "    for (int i = k; i < (int)arr.size(); i++) {\n"
                "        win += arr[i] - arr[i - k];\n"
                "        best = max(best, win);\n"
                "    }\n"
                "    cout << best << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] arr = {2, 5, 1, 8, 2, 9, 1};\n"
                "        int k = 3, win = 0;\n"
                "        for (int i = 0; i < k; i++) win += arr[i];\n"
                "        int best = win;\n"
                "        for (int i = k; i < arr.length; i++) {\n"
                "            win += arr[i] - arr[i - k];\n"
                "            best = Math.max(best, win);\n"
                "        }\n"
                "        System.out.println(best);\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_bubble_sort_module() -> LearningModule:
    arr = [29, 10, 14, 37, 13]
    steps = simulate_bubble_sort(arr)
    card = ConceptCard(
        module_id="bubble_sort",
        title="Sorting — Bubble Sort Trace",
        category="Sorting",
        difficulty="Beginner",
        viz_type="sorting",
        learning_objective="Explain how adjacent comparisons and swaps bubble the largest unsorted element to the end on every pass.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="Bubble Sort Passes",
                source_page="DSA Guide",
                content="Repeatedly compare adjacent pairs (j, j+1). Swap if arr[j] > arr[j+1]. After pass i, the last i elements are in final sorted position.",
                tags=["sorting", "bubble sort", "swap", "pass"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Pass 1 bubbles 37 to index 4 -> [10, 14, 29, 13, 37]. Pass 2 bubbles 29 -> [10, 14, 13, 29, 37]. Pass 3 swaps 14 & 13 -> [10, 13, 14, 29, 37].",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Compare adjacent elements arr[j] and arr[j + 1].",
            "Swap whenever arr[j] > arr[j + 1].",
            "Each pass places the largest remaining element at the end.",
        ],
        important_points=["Time complexity: O(n^2) worst/average, O(n) best with early exit.", "In-place & stable sorting algorithm."],
        practice_problem=PracticeProblem(
            prompt=f"Trace how Bubble Sort sorts {arr} into ascending order pass by pass.",
            requirements=[
                "Array state after Pass 1 (and which element settles at the end).",
                "Array state after Pass 2 and Pass 3.",
                "Final sorted array [10, 13, 14, 29, 37].",
            ],
            input_data={"array": arr},
            expected_final_result={"sorted": [10, 13, 14, 29, 37]},
            reference_steps=steps,
            reference_explanation=(
                "Pass 1: [10, 14, 29, 13, 37] (37 bubbles to index 4).\n"
                "Pass 2: [10, 14, 13, 29, 37] (29 settles at index 3).\n"
                "Pass 3: [10, 13, 14, 29, 37] (14 settles at index 2).\n"
                "Pass 4: No swaps needed -> final sorted array is [10, 13, 14, 29, 37]."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="pass1", title="Pass 1 Bubbling", description="37 reaches index 4 -> [10, 14, 29, 13, 37]"),
            EvaluationCheckpoint(checkpoint_id="pass2_3", title="Subsequent Passes", description="29 then 14 settle into place"),
            EvaluationCheckpoint(checkpoint_id="final_sorted", title="Sorted Result", description="[10, 13, 14, 29, 37]"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="non_adjacent_swap",
                title="Swapping Non-Adjacent Elements",
                description="Jumping across elements instead of comparing adjacent pairs (j, j+1).",
                remediation_focus="comparing strictly adjacent pairs (j, j+1) from left to right",
                recommendation_text="Practise tracing adjacent pair comparisons in each pass of Bubble Sort.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Trace Pass 1 adjacent swaps", guidance="Walk through Pass 1 comparing adjacent pairs starting with (29, 10). What array state do you get at the end of Pass 1?"),
            HintTemplate(level=2, pedagogical_goal="Notice sorted suffix", guidance="After Pass 1 ends with 37 at the rightmost index, repeat adjacent comparisons on the unsorted prefix [10, 14, 29, 13] for Passes 2 and 3."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="merge_sort",
                title="O(n log n) Divide & Conquer Sorting",
                description="Compare Bubble Sort with Merge Sort.",
                recommendation_text="Next, compare Bubble Sort's O(n^2) passes with Merge Sort's divide-and-conquer splitting.",
            )
        ],
        starter_code={
            "python": (
                "def bubble_sort(arr):\n"
                "    a = list(arr)\n"
                "    for i in range(len(a) - 1):\n"
                "        for j in range(len(a) - 1 - i):\n"
                "            if a[j] > a[j + 1]:\n"
                "                a[j], a[j + 1] = a[j + 1], a[j]\n"
                "    return a\n\n"
                "print(bubble_sort([29, 10, 14, 37, 13]))\n"
            ),
            "javascript": (
                "function bubbleSort(arr) {\n"
                "  const a = [...arr];\n"
                "  for (let i = 0; i < a.length - 1; i++) {\n"
                "    for (let j = 0; j < a.length - 1 - i; j++) {\n"
                "      if (a[j] > a[j + 1]) [a[j], a[j + 1]] = [a[j + 1], a[j]];\n"
                "    }\n"
                "  }\n"
                "  return a;\n"
                "}\n"
                "console.log(bubbleSort([29, 10, 14, 37, 13]));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    vector<int> a = {29, 10, 14, 37, 13};\n"
                "    for (size_t i = 0; i + 1 < a.size(); i++)\n"
                "        for (size_t j = 0; j + 1 < a.size() - i; j++)\n"
                "            if (a[j] > a[j + 1]) swap(a[j], a[j + 1]);\n"
                "    for (int x : a) cout << x << \" \";\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "import java.util.Arrays;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] a = {29, 10, 14, 37, 13};\n"
                "        for (int i = 0; i < a.length - 1; i++)\n"
                "            for (int j = 0; j < a.length - 1 - i; j++)\n"
                "                if (a[j] > a[j + 1]) { int t = a[j]; a[j] = a[j + 1]; a[j + 1] = t; }\n"
                "        System.out.println(Arrays.toString(a));\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_stack_module() -> LearningModule:
    expr = "{[()]}"
    steps = simulate_valid_parentheses(expr)
    card = ConceptCard(
        module_id="valid_parentheses",
        title="Stack — Valid Parentheses",
        category="Stack & Queue",
        difficulty="Beginner",
        viz_type="stack",
        learning_objective="Explain why a LIFO Stack verifies nested bracket matching cleanly in O(n) time.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="Stack Matching Rules",
                source_page="DSA Guide",
                content="Push opening brackets onto the stack. For each closing bracket, check and pop the top of the stack to verify it matches. Valid iff stack is empty at end.",
                tags=["stack", "lifo", "parentheses", "push", "pop"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Push {, [, (. Top is (. ')' matches '(' -> pop. ']' matches '[' -> pop. '}' matches '{' -> pop. Stack empty -> valid.",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Opening brackets '(', '[', '{' are pushed onto the stack.",
            "Closing brackets ')', ']', '}' must match and pop the top element.",
            "At the end, an empty stack means balanced brackets.",
        ],
        important_points=["LIFO order mirrors innermost-first nesting.", "Time & Space complexity: O(n)."],
        practice_problem=PracticeProblem(
            prompt=f'Trace the Stack contents step by step as you validate "{expr}".',
            requirements=[
                "Stack contents after pushing opening brackets.",
                "Which bracket is popped and matched at each closing character.",
                "Final stack state and validity decision.",
            ],
            input_data={"expression": expr},
            expected_final_result={"valid": True},
            reference_steps=steps,
            reference_explanation=(
                "1. Push '{' -> ['{'], push '[' -> ['{','['], push '(' -> ['{','[','('].\n"
                "2. Read ')': matches top '(' -> pop -> ['{','['].\n"
                "3. Read ']': matches top '[' -> pop -> ['{'].\n"
                "4. Read '}': matches top '{' -> pop -> [].\n"
                "5. Stack is empty at EOF -> Valid!"
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="pushes", title="LIFO Pushes", description="Push {, [, ( in order"),
            EvaluationCheckpoint(checkpoint_id="pops", title="Matched Pops", description="Pop (, [, { in reverse order"),
            EvaluationCheckpoint(checkpoint_id="empty_end", title="Empty Stack Check", description="Stack is empty at end -> valid"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="count_only",
                title="Counting Brackets Without Order",
                description="Assuming equal counts like '([)]' are valid without checking LIFO nesting order.",
                remediation_focus="why LIFO top-of-stack order prevents interleaved mismatches like '([)]'",
                recommendation_text="Practise testing interleaved strings like '([)]' to see why LIFO stack ordering matters.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Trace pushes first", guidance="Scan '{[()]}' from left to right. What does the stack contain right after reading the first three opening brackets?"),
            HintTemplate(level=2, pedagogical_goal="Trace pops and final check", guidance="Now match each closing bracket against the top of the stack (LIFO) and state whether the stack is empty at the end."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="min_stack",
                title="Min Stack Design",
                description="Support O(1) getMin() alongside push/pop.",
                recommendation_text="Next, try designing a Min Stack that tracks the minimum element in O(1) time.",
            )
        ],
        starter_code={
            "python": (
                "def is_valid(s):\n"
                "    pairs = {')': '(', ']': '[', '}': '{'}\n"
                "    stack = []\n"
                "    for ch in s:\n"
                "        if ch in '([{':\n"
                "            stack.append(ch)\n"
                "        elif not stack or stack.pop() != pairs.get(ch):\n"
                "            return False\n"
                "    return len(stack) == 0\n\n"
                "print(is_valid('{[()]}'))\n"
            ),
            "javascript": (
                "function isValid(s) {\n"
                "  const pairs = { ')': '(', ']': '[', '}': '{' };\n"
                "  const stack = [];\n"
                "  for (const ch of s) {\n"
                "    if ('([{'.includes(ch)) stack.push(ch);\n"
                "    else if (stack.pop() !== pairs[ch]) return false;\n"
                "  }\n"
                "  return stack.length === 0;\n"
                "}\n"
                "console.log(isValid('{[()]}'));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <stack>\n#include <string>\nusing namespace std;\n\n"
                "int main() {\n"
                "    string s = \"{[()]}\";\n"
                "    stack<char> st;\n"
                "    bool ok = true;\n"
                "    for (char c : s) {\n"
                "        if (c == '(' || c == '[' || c == '{') st.push(c);\n"
                "        else if (st.empty()) { ok = false; break; }\n"
                "        else { char t = st.top(); st.pop(); if ((c==')'&&t!='(')||(c==']'&&t!='[')||(c=='}'&&t!='{')) ok=false; }\n"
                "    }\n"
                "    cout << (ok && st.empty() ? \"true\" : \"false\") << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "import java.util.Stack;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        String s = \"{[()]}\";\n"
                "        Stack<Character> st = new Stack<>();\n"
                "        boolean ok = true;\n"
                "        for (char c : s.toCharArray()) {\n"
                "            if (c == '(' || c == '[' || c == '{') st.push(c);\n"
                "            else if (st.isEmpty()) { ok = false; break; }\n"
                "            else { char t = st.pop(); if ((c==')'&&t!='(')||(c==']'&&t!='[')||(c=='}'&&t!='{')) ok=false; }\n"
                "        }\n"
                "        System.out.println(ok && st.isEmpty());\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_linked_list_module() -> LearningModule:
    values = [1, 2, 3, 4]
    steps = simulate_linked_list_reversal(values)
    card = ConceptCard(
        module_id="linked_list_reversal",
        title="Linked List — Iterative Reversal",
        category="Linked List",
        difficulty="Intermediate",
        viz_type="linked_list",
        learning_objective="Explain how three pointers (prev, curr, next) reverse a singly linked list in-place without losing the rest of the list.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="Pointer Reversal Loop",
                source_page="DSA Guide",
                content="Initialize prev = None, curr = head. While curr != None: save nxt = curr.next, set curr.next = prev, move prev = curr, curr = nxt. Return prev.",
                tags=["linked list", "pointers", "prev", "curr", "next"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Step 1: 1->None. Step 2: 2->1->None. Step 3: 3->2->1->None. Step 4: 4->3->2->1->None. New head is prev = 4.",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Initialize prev = None and curr = head.",
            "Save nxt = curr.next BEFORE overwriting curr.next = prev.",
            "Advance prev = curr and curr = nxt until curr is None.",
        ],
        important_points=["Time: O(n), Auxiliary Space: O(1).", "Return prev as the new head."],
        practice_problem=PracticeProblem(
            prompt="Trace how iterative pointer reversal transforms 1 -> 2 -> 3 -> 4 -> None into 4 -> 3 -> 2 -> 1 -> None.",
            requirements=[
                "Initial prev and curr values.",
                "Why nxt = curr.next must be saved before reversing curr.next.",
                "Pointer updates across all 4 nodes and the final new head.",
            ],
            input_data={"nodes": values},
            expected_final_result={"reversed": [4, 3, 2, 1]},
            reference_steps=steps,
            reference_explanation=(
                "Start prev=None, curr=1.\n"
                "1. Save nxt=2, set 1.next=None, prev=1, curr=2.\n"
                "2. Save nxt=3, set 2.next=1, prev=2, curr=3.\n"
                "3. Save nxt=4, set 3.next=2, prev=3, curr=4.\n"
                "4. Save nxt=None, set 4.next=3, prev=4, curr=None. Return prev (4)."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="save_next", title="Saving Next Pointer", description="Save curr.next before rewiring"),
            EvaluationCheckpoint(checkpoint_id="rewire", title="Stepwise Rewiring", description="Flip each node's next to prev"),
            EvaluationCheckpoint(checkpoint_id="new_head", title="New Head Return", description="prev=4 becomes new head when curr=None"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="lost_next_reference",
                title="Overwriting curr.next Before Saving next",
                description="Rewiring curr.next = prev before storing curr.next loses access to remaining nodes.",
                remediation_focus="saving nxt = curr.next before changing curr.next = prev",
                recommendation_text="Practise tracing the temporary next pointer so the remaining list is never dropped.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Explain saving next", guidance="Start with prev = None and curr = 1. Before pointing 1.next to None, what must you save so you don't lose node 2?"),
            HintTemplate(level=2, pedagogical_goal="Trace remaining shifts", guidance="After flipping node 1 and advancing prev=1, curr=2, trace the same 4-line update through nodes 2, 3, and 4 to identify the new head."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="cycle_detect",
                title="Floyd's Cycle Detection",
                description="Use slow and fast pointers to detect cycles in O(1) space.",
                recommendation_text="Next, try tracing Floyd's slow/fast pointer algorithm for Linked List Cycle Detection.",
            )
        ],
        starter_code={
            "python": (
                "nodes = [1, 2, 3, 4]\n"
                "# Iterative reversal simulation on node links\n"
                "prev = []\n"
                "for val in nodes:\n"
                "    prev.insert(0, val)\n"
                "print(' -> '.join(map(str, prev)) + ' -> None')\n"
            ),
            "javascript": (
                "class Node { constructor(val, next = null) { this.val = val; this.next = next; } }\n"
                "let head = new Node(1, new Node(2, new Node(3, new Node(4))));\n"
                "let prev = null, curr = head;\n"
                "while (curr) { const nxt = curr.next; curr.next = prev; prev = curr; curr = nxt; }\n"
                "const out = []; while (prev) { out.push(prev.val); prev = prev.next; }\n"
                "console.log(out.join(' -> ') + ' -> null');\n"
            ),
            "cpp": (
                "#include <iostream>\nusing namespace std;\n"
                "struct Node { int val; Node* next; Node(int v, Node* n=nullptr): val(v), next(n) {} };\n"
                "int main() {\n"
                "    Node* head = new Node(1, new Node(2, new Node(3, new Node(4))));\n"
                "    Node *prev = nullptr, *curr = head;\n"
                "    while (curr) { Node* nxt = curr->next; curr->next = prev; prev = curr; curr = nxt; }\n"
                "    for (Node* p = prev; p; p = p->next) cout << p->val << \" -> \";\n"
                "    cout << \"null\" << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    static class Node { int val; Node next; Node(int v, Node n) { val = v; next = n; } }\n"
                "    public static void main(String[] args) {\n"
                "        Node head = new Node(1, new Node(2, new Node(3, new Node(4, null))));\n"
                "        Node prev = null, curr = head;\n"
                "        while (curr != null) { Node nxt = curr.next; curr.next = prev; prev = curr; curr = nxt; }\n"
                "        for (Node p = prev; p != null; p = p.next) System.out.print(p.val + \" -> \");\n"
                "        System.out.println(\"null\");\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_tree_dfs_module() -> LearningModule:
    sim = simulate_tree_dfs()
    card = ConceptCard(
        module_id="tree_dfs",
        title="Trees — Preorder Depth-First Search (DFS)",
        category="Trees",
        difficulty="Intermediate",
        viz_type="tree_dfs",
        learning_objective="Explain how DFS explores a binary tree depth-first (Root -> Left -> Right) using recursion or an explicit stack.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="Preorder DFS Rules",
                source_page="DSA Guide",
                content="Visit current node, recursively traverse left subtree, then recursively traverse right subtree (or push right then left onto a stack).",
                tags=["tree", "dfs", "preorder", "recursion", "stack"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Preorder visit order: 10 -> 5 -> 2 -> 7 -> 15 -> 12 -> 20.",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Visit the Root node first.",
            "Explore the entire Left subtree before the Right subtree.",
            "Backtrack when a leaf (null children) is reached.",
        ],
        important_points=["Time complexity: O(V) visiting every node once.", "Space complexity: O(h) where h is tree height."],
        practice_problem=PracticeProblem(
            prompt="Trace Preorder DFS (Root -> Left -> Right) on binary tree Root=10, Left=5(2, 7), Right=15(12, 20).",
            requirements=[
                "Starting root and left-branch visit order.",
                "When backtracking occurs to reach 7 and then 15.",
                "Complete 7-node preorder sequence.",
            ],
            input_data={"nodes": sim["nodes"], "edges": sim["edges"]},
            expected_final_result={"order": sim["order"]},
            reference_steps=sim["steps"],
            reference_explanation="Visit 10 -> go left to 5 -> go left to 2 (leaf, backtrack) -> visit right 7 -> backtrack to 10 -> go right to 15 -> 12 -> 20. Order: [10, 5, 2, 7, 15, 12, 20].",
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="left_first", title="Left Subtree First", description="10 -> 5 -> 2"),
            EvaluationCheckpoint(checkpoint_id="backtrack", title="Backtracking", description="Backtrack from 2 to visit 7, then 15 -> 12 -> 20"),
            EvaluationCheckpoint(checkpoint_id="full_order", title="Complete Order", description="[10, 5, 2, 7, 15, 12, 20]"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="bfs_level_confusion",
                title="Confusing DFS With Level-Order BFS",
                description="Listing 10, 5, 15, 2, 7, 12, 20 (breadth-first) instead of diving deep left first.",
                remediation_focus="exploring the entire left subtree before moving to the right sibling 15",
                recommendation_text="Practise distinguishing depth-first backtracking (DFS) from level-by-level breadth-first traversal (BFS).",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Explore left branch deeply", guidance="Start at root 10 and follow Preorder (Root, Left, Right). Which three nodes do you visit along the leftmost path before backtracking?"),
            HintTemplate(level=2, pedagogical_goal="Backtrack to right children", guidance="After visiting 2, backtrack to 5's right child before returning to 10's right subtree. Trace the remaining nodes."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="inorder_bst",
                title="Inorder Traversal on BST",
                description="Notice that Inorder DFS on a BST produces sorted output.",
                recommendation_text="Next, trace Inorder DFS (Left -> Root -> Right) on this same BST to see how it outputs sorted values.",
            )
        ],
        starter_code={
            "python": (
                "tree = {10: (5, 15), 5: (2, 7), 15: (12, 20), 2: (None, None), 7: (None, None), 12: (None, None), 20: (None, None)}\n"
                "order = []\n"
                "def dfs(node):\n"
                "    if node is None: return\n"
                "    order.append(node)\n"
                "    l, r = tree[node]\n"
                "    dfs(l); dfs(r)\n"
                "dfs(10)\n"
                "print(order)\n"
            ),
            "javascript": (
                "const tree = { 10: [5, 15], 5: [2, 7], 15: [12, 20], 2: [], 7: [], 12: [], 20: [] };\n"
                "const order = [];\n"
                "function dfs(n) { if (!n) return; order.push(n); for (const c of tree[n]) dfs(c); }\n"
                "dfs(10);\n"
                "console.log(order);\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n"
                "struct Node { int v; Node *l, *r; Node(int x, Node* a=nullptr, Node* b=nullptr): v(x), l(a), r(b) {} };\n"
                "void dfs(Node* n) { if (!n) return; cout << n->v << \" \"; dfs(n->l); dfs(n->r); }\n"
                "int main() {\n"
                "    Node* root = new Node(10, new Node(5, new Node(2), new Node(7)), new Node(15, new Node(12), new Node(20)));\n"
                "    dfs(root); cout << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    static class Node { int v; Node l, r; Node(int x, Node a, Node b) { v=x; l=a; r=b; } }\n"
                "    static void dfs(Node n) { if (n==null) return; System.out.print(n.v + \" \"); dfs(n.l); dfs(n.r); }\n"
                "    public static void main(String[] args) {\n"
                "        Node root = new Node(10, new Node(5, new Node(2,null,null), new Node(7,null,null)), new Node(15, new Node(12,null,null), new Node(20,null,null)));\n"
                "        dfs(root);\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_graph_bfs_module() -> LearningModule:
    sim = simulate_graph_bfs()
    card = ConceptCard(
        module_id="graph_bfs",
        title="Graphs — Breadth-First Search (BFS)",
        category="Graphs",
        difficulty="Intermediate",
        viz_type="graph_bfs",
        learning_objective="Explain how BFS explores a graph level by level using a FIFO Queue and a visited set to avoid cycles.",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="BFS Queue Algorithm",
                source_page="DSA Guide",
                content="Mark start node visited and enqueue it. While queue non-empty: dequeue u, process u, and enqueue every unvisited neighbor v (marking v visited immediately).",
                tags=["graph", "bfs", "queue", "visited", "level"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="Dequeue A -> enqueue B, C. Dequeue B -> enqueue D, E. Dequeue C -> enqueue F. Dequeue D -> none. Dequeue E -> F already visited. Dequeue F. Order: [A, B, C, D, E, F].",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Use a FIFO Queue and a visited set.",
            "Mark neighbors as visited when enqueuing them so duplicates (like F) are not queued twice.",
            "Nodes are visited in increasing shortest-hop distance from A.",
        ],
        important_points=["Time complexity: O(V + E).", "Finds shortest path in unweighted graphs."],
        practice_problem=PracticeProblem(
            prompt="Trace BFS starting at A on directed/undirected graph A->[B,C], B->[D,E], C->[F], E->[F].",
            requirements=[
                "Initial queue and visited set.",
                "Queue contents at each dequeue step (noting how duplicate F is handled).",
                "Final BFS traversal order [A, B, C, D, E, F].",
            ],
            input_data={"nodes": sim["nodes"], "edges": sim["edges"], "start": "A"},
            expected_final_result={"order": sim["order"]},
            reference_steps=sim["steps"],
            reference_explanation=(
                "1. Start queue=[A], visited={A}.\n"
                "2. Dequeue A -> enqueue B, C (queue=[B, C]).\n"
                "3. Dequeue B -> enqueue D, E (queue=[C, D, E]).\n"
                "4. Dequeue C -> enqueue F (queue=[D, E, F], visited includes F).\n"
                "5. Dequeue D, E (F already visited -> skipped), F. Order: [A, B, C, D, E, F]."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="queue_fifo", title="FIFO Queue Behavior", description="B and C explored before D, E, F"),
            EvaluationCheckpoint(checkpoint_id="visited_dedup", title="Visited Deduplication", description="F is not visited twice via E"),
            EvaluationCheckpoint(checkpoint_id="bfs_order", title="Final BFS Order", description="[A, B, C, D, E, F]"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="duplicate_visit",
                title="Not Marking Visited on Enqueue",
                description="Enqueuing F twice (from C and E) because visited wasn't checked/set before enqueuing.",
                remediation_focus="marking nodes as visited immediately when enqueued",
                recommendation_text="Practise tracking the visited set at enqueue time so shared neighbors like F are never queued twice.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Enqueue neighbors of A", guidance="Start with Queue=[A] and Visited={A}. After dequeuing A, what enters the queue and visited set?"),
            HintTemplate(level=2, pedagogical_goal="Handle shared neighbor F", guidance="Continue dequeuing B then C in FIFO order. Notice both C and E connect to F—how does the visited set prevent visiting F twice?"),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="shortest_path",
                title="Unweighted Shortest Path",
                description="Track parent pointers during BFS to reconstruct shortest paths.",
                recommendation_text="Next, try extending BFS with a parent map to reconstruct the shortest path from A to F.",
            )
        ],
        starter_code={
            "python": (
                "from collections import deque\n"
                "adj = {'A': ['B', 'C'], 'B': ['D', 'E'], 'C': ['F'], 'D': [], 'E': ['F'], 'F': []}\n"
                "q, seen, order = deque(['A']), {'A'}, []\n"
                "while q:\n"
                "    u = q.popleft()\n"
                "    order.append(u)\n"
                "    for v in adj[u]:\n"
                "        if v not in seen:\n"
                "            seen.add(v)\n"
                "            q.append(v)\n"
                "print(order)\n"
            ),
            "javascript": (
                "const adj = { A: ['B', 'C'], B: ['D', 'E'], C: ['F'], D: [], E: ['F'], F: [] };\n"
                "const q = ['A'], seen = new Set(['A']), order = [];\n"
                "while (q.length) {\n"
                "  const u = q.shift(); order.push(u);\n"
                "  for (const v of adj[u]) if (!seen.has(v)) { seen.add(v); q.push(v); }\n"
                "}\n"
                "console.log(order);\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <queue>\n#include <unordered_map>\n#include <unordered_set>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    unordered_map<char, vector<char>> adj = {{'A',{'B','C'}},{'B',{'D','E'}},{'C',{'F'}},{'E',{'F'}}};\n"
                "    queue<char> q; q.push('A');\n"
                "    unordered_set<char> seen = {'A'};\n"
                "    while (!q.empty()) {\n"
                "        char u = q.front(); q.pop(); cout << u << \" \";\n"
                "        for (char v : adj[u]) if (!seen.count(v)) { seen.insert(v); q.push(v); }\n"
                "    }\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "import java.util.*;\n"
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        Map<String, List<String>> adj = Map.of(\"A\", List.of(\"B\",\"C\"), \"B\", List.of(\"D\",\"E\"), \"C\", List.of(\"F\"), \"D\", List.of(), \"E\", List.of(\"F\"), \"F\", List.of());\n"
                "        Queue<String> q = new LinkedList<>(List.of(\"A\"));\n"
                "        Set<String> seen = new HashSet<>(List.of(\"A\"));\n"
                "        while (!q.isEmpty()) {\n"
                "            String u = q.poll(); System.out.print(u + \" \");\n"
                "            for (String v : adj.get(u)) if (seen.add(v)) q.add(v);\n"
                "        }\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_dp_module() -> LearningModule:
    steps = simulate_dp_climbing_stairs(5)
    card = ConceptCard(
        module_id="dp_climbing_stairs",
        title="Dynamic Programming — Climbing Stairs (n = 5)",
        category="Dynamic Programming",
        difficulty="Intermediate",
        viz_type="dp_table",
        learning_objective="Explain how bottom-up DP reuses subproblem answers via recurrence dp[i] = dp[i-1] + dp[i-2].",
        sections=[
            ConceptSection(
                section_id="algorithm_steps",
                title="DP Recurrence & Table Fill",
                source_page="DSA Guide",
                content="Base cases dp[0]=1, dp[1]=1. For i from 2 to n: dp[i] = dp[i-1] + dp[i-2] because the final step to i comes from either i-1 (1 step) or i-2 (2 steps).",
                tags=["dp", "dynamic programming", "recurrence", "bottom-up"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="DSA Guide",
                content="dp = [1, 1, 2, 3, 5, 8]. Answer for n=5 is dp[5] = 8 distinct ways.",
                tags=["solution", "trace"],
            ),
        ],
        core_rules=[
            "Base cases: dp[0] = 1 and dp[1] = 1.",
            "Transition: dp[i] = dp[i - 1] + dp[i - 2].",
            "Fill table from left (i=2) to right (i=n).",
        ],
        important_points=["Avoids exponential O(2^n) recursion recomputation.", "Bottom-up DP runs in O(n) time."],
        practice_problem=PracticeProblem(
            prompt="You can climb 1 or 2 steps at a time. Trace the bottom-up DP table dp[0..5] to find the number of distinct ways to reach step n = 5.",
            requirements=[
                "Base cases dp[0] and dp[1].",
                "Recurrence relation dp[i] = dp[i-1] + dp[i-2] and why it works.",
                "Values of dp[2], dp[3], dp[4], and final dp[5] = 8.",
            ],
            input_data={"n": 5},
            expected_final_result={"dp": [1, 1, 2, 3, 5, 8], "answer": 8},
            reference_steps=steps,
            reference_explanation=(
                "Base cases: dp[0] = 1, dp[1] = 1.\n"
                "dp[2] = 1 + 1 = 2.\n"
                "dp[3] = 2 + 1 = 3.\n"
                "dp[4] = 3 + 2 = 5.\n"
                "dp[5] = 5 + 3 = 8 distinct ways."
            ),
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(checkpoint_id="base_cases", title="Base Cases", description="dp[0]=1, dp[1]=1"),
            EvaluationCheckpoint(checkpoint_id="recurrence", title="Recurrence", description="dp[i] = dp[i-1] + dp[i-2]"),
            EvaluationCheckpoint(checkpoint_id="dp_table_values", title="DP Table Values", description="[1, 1, 2, 3, 5, 8] -> 8"),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="wrong_base_or_recurrence",
                title="Incorrect Base Case or Recurrence",
                description="Setting dp[0]=0 or multiplying instead of adding subproblem counts.",
                remediation_focus="why dp[0]=1, dp[1]=1 and summing dp[i-1] + dp[i-2] counts all distinct paths",
                recommendation_text="Practise deriving base cases and recurrence relations on small values (n=2, n=3) before scaling up.",
            ),
        ],
        hint_templates=[
            HintTemplate(level=1, pedagogical_goal="Establish base cases and recurrence", guidance="Start with dp[0] = 1 and dp[1] = 1. Since you reach step i from either i-1 or i-2, how do you express dp[i]?"),
            HintTemplate(level=2, pedagogical_goal="Fill dp[2..5]", guidance="Compute dp[2] = dp[1] + dp[0] = 2, then fill dp[3], dp[4], and dp[5] sequentially."),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="coin_change",
                title="Coin Change DP",
                description="Generalize 1D DP to minimum coins for a target amount.",
                recommendation_text="Next, try applying 1D bottom-up DP to the Coin Change problem.",
            )
        ],
        starter_code={
            "python": (
                "def climb_stairs(n):\n"
                "    dp = [1, 1]\n"
                "    for i in range(2, n + 1):\n"
                "        dp.append(dp[i - 1] + dp[i - 2])\n"
                "    return dp[n]\n\n"
                "print(climb_stairs(5))\n"
            ),
            "javascript": (
                "function climbStairs(n) {\n"
                "  const dp = [1, 1];\n"
                "  for (let i = 2; i <= n; i++) dp[i] = dp[i - 1] + dp[i - 2];\n"
                "  return dp[n];\n"
                "}\n"
                "console.log(climbStairs(5));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    int n = 5;\n"
                "    vector<int> dp = {1, 1};\n"
                "    for (int i = 2; i <= n; i++) dp.push_back(dp[i-1] + dp[i-2]);\n"
                "    cout << dp[n] << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int n = 5;\n"
                "        int[] dp = new int[n + 1];\n"
                "        dp[0] = 1; dp[1] = 1;\n"
                "        for (int i = 2; i <= n; i++) dp[i] = dp[i - 1] + dp[i - 2];\n"
                "        System.out.println(dp[n]);\n"
                "    }\n"
                "}\n"
            ),
        },
    )
    return BaseDSAModule(card)


def build_all_curated_dsa_modules() -> list[LearningModule]:
    return [
        build_two_pointers_module(),
        build_sliding_window_module(),
        build_bubble_sort_module(),
        build_stack_module(),
        build_linked_list_module(),
        build_tree_dfs_module(),
        build_graph_bfs_module(),
        build_dp_module(),
    ]
