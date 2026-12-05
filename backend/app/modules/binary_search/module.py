"""Authoritative Binary Search Concept Card module from Promptwars-ps.pdf."""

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
from app.modules.binary_search.simulator import (
    simulate_binary_search,
    verify_binary_search_claims,
)

BINARY_SEARCH_ARRAY = [3, 8, 12, 17, 23, 31, 38, 42, 56]
BINARY_SEARCH_TARGET = 31


def _build_concept_card() -> ConceptCard:
    sim = simulate_binary_search(BINARY_SEARCH_ARRAY, BINARY_SEARCH_TARGET)
    reference_explanation = (
        "1. Initialize low = 0 and high = 8.\n"
        "2. Iteration 1: mid = floor((0 + 8) / 2) = 4, array[4] = 23. "
        "Since 31 > 23, discard the left half by updating low = 4 + 1 = 5 (high stays 8).\n"
        "3. Iteration 2: mid = floor((5 + 8) / 2) = 6, array[6] = 38. "
        "Since 31 < 38, discard the right half by updating high = 6 - 1 = 5 (low stays 5).\n"
        "4. Iteration 3: mid = floor((5 + 5) / 2) = 5, array[5] = 31. "
        "Target 31 is found at index 5 after inspecting 3 middle elements."
    )

    return ConceptCard(
        module_id="binary_search",
        title="Binary Search",
        category="Searching",
        difficulty="Beginner",
        viz_type="binary_search",
        complexity="O(log n) time · O(1) space",
        preview_snippet="[3, 8, 12, 17, 23, 31, 38, 42, 56] · target 31",
        learning_objective=(
            "By the end of the learning interaction, the learner should be able to explain "
            "how Binary Search works on a sorted array, trace the changes to its search "
            "boundaries, and identify the position of a target element."
        ),
        sections=[
            ConceptSection(
                section_id="learning_objective",
                title="Learning Objective",
                source_page="Page 2",
                content=(
                    "Explain how Binary Search works on a sorted array, trace the changes "
                    "to its search boundaries, and identify the position of a target element."
                ),
                tags=["objective", "overview"],
            ),
            ConceptSection(
                section_id="what_is_binary_search",
                title="What is Binary Search?",
                source_page="Page 2",
                content=(
                    "Binary Search is an efficient searching algorithm used to find an element "
                    "in a sorted collection. Instead of checking every element one by one, it "
                    "repeatedly divides the search range into two halves."
                ),
                tags=["definition", "halving", "sorted"],
            ),
            ConceptSection(
                section_id="algorithm_steps",
                title="How Binary Search Works",
                source_page="Pages 2-3",
                content=(
                    "For an array sorted in ascending order: "
                    "1. Initialise low to the first index (0) and high to the last index (n - 1). "
                    "2. Calculate the middle index: mid = floor((low + high) / 2). "
                    "3. Compare array[mid] with the target: "
                    "- If array[mid] == target, the element has been found. "
                    "- If array[mid] < target, continue searching the right half by updating low = mid + 1. "
                    "- If array[mid] > target, continue searching the left half by updating high = mid - 1. "
                    "4. Repeat while low <= high. "
                    "5. If low > high, the target is not present."
                ),
                tags=["algorithm", "mid", "low", "high", "termination", "bounds"],
            ),
            ConceptSection(
                section_id="important_points",
                title="Important Points",
                source_page="Page 3",
                content=(
                    "- The input must be sorted in ascending order.\n"
                    "- Array indexing starts from zero.\n"
                    "- Each iteration eliminates approximately half of the remaining search range.\n"
                    "- Time complexity: O(log n).\n"
                    "- Auxiliary space for the iterative approach: O(1).\n"
                    "- This card assumes that all array elements are distinct."
                ),
                tags=["sorted", "zero-indexed", "complexity", "halving"],
            ),
            ConceptSection(
                section_id="practice_problem",
                title="Practice Problem",
                source_page="Page 3",
                content=(
                    "Sorted array: [3, 8, 12, 17, 23, 31, 38, 42, 56], target element: 31. "
                    "Explain how Binary Search locates the target, including: "
                    "(1) initial low and high, (2) mid index and array[mid] in every iteration, "
                    "(3) how low or high changes after each comparison, "
                    "(4) final index at which the target is found, and "
                    "(5) number of middle elements inspected."
                ),
                tags=["practice", "problem"],
            ),
            ConceptSection(
                section_id="reference_answer",
                title="Reference Answer",
                source_page="Pages 3-4",
                content=(
                    "Iteration 1: low=0, high=8, mid=4, array[4]=23 -> 31 is greater, set low=5. "
                    "Iteration 2: low=5, high=8, mid=6, array[6]=38 -> 31 is smaller, set high=5. "
                    "Iteration 3: low=5, high=5, mid=5, array[5]=31 -> Target found. "
                    "Final result: target=31, index=5, middle elements inspected=3, search successful=Yes. "
                    "Equivalent explanations or tables are accepted."
                ),
                tags=["solution", "reference", "trace"],
            ),
        ],
        core_rules=[
            "Initialise low = 0 and high = len(array) - 1.",
            "Calculate mid = floor((low + high) / 2).",
            "If array[mid] == target, target is found.",
            "If array[mid] < target, update low = mid + 1.",
            "If array[mid] > target, update high = mid - 1.",
            "Repeat while low <= high; if low > high, target is absent.",
        ],
        important_points=[
            "The input must be sorted in ascending order.",
            "Array indexing starts from zero.",
            "Each iteration eliminates approximately half of the remaining search range.",
            "Time complexity: O(log n).",
            "Auxiliary space for the iterative approach: O(1).",
            "All array elements are assumed distinct.",
        ],
        practice_problem=PracticeProblem(
            prompt=(
                "Consider the following sorted array: [3, 8, 12, 17, 23, 31, 38, 42, 56]. "
                "Your target element is 31. Explain how Binary Search locates the target."
            ),
            requirements=[
                "The initial values of low and high.",
                "The mid index and corresponding array element in every iteration.",
                "How low or high changes after each comparison.",
                "The final index at which the target is found.",
                "The number of middle elements inspected.",
            ],
            input_data={
                "array": BINARY_SEARCH_ARRAY,
                "target": BINARY_SEARCH_TARGET,
            },
            expected_final_result={
                "target": BINARY_SEARCH_TARGET,
                "final_index": sim["final_index"],
                "inspected_count": sim["inspected_count"],
                "search_successful": True,
                "mid_sequence": sim["mid_sequence"],
            },
            reference_steps=sim["steps"],
            reference_explanation=reference_explanation,
        ),
        evaluation_checkpoints=[
            EvaluationCheckpoint(
                checkpoint_id="sorted_input",
                title="Sorted Input Requirement",
                description="Why Binary Search requires sorted input so half the range can be safely discarded.",
                required_for_trace=False,
                conceptual=True,
            ),
            EvaluationCheckpoint(
                checkpoint_id="mid_calculation",
                title="Middle Index Calculation",
                description="How mid = floor((low + high) / 2) is calculated using zero-based indices.",
                required_for_trace=True,
                conceptual=True,
            ),
            EvaluationCheckpoint(
                checkpoint_id="half_elimination",
                title="Half-Range Elimination",
                description="Why one half of the search range can be discarded after comparing array[mid] to target.",
                required_for_trace=False,
                conceptual=True,
            ),
            EvaluationCheckpoint(
                checkpoint_id="boundary_updates",
                title="Boundary Updates (low / high)",
                description="Updating low = mid + 1 when target > array[mid] and high = mid - 1 when target < array[mid].",
                required_for_trace=True,
                conceptual=True,
            ),
            EvaluationCheckpoint(
                checkpoint_id="termination_and_result",
                title="Termination & Final Result",
                description="Terminating when target is found (index 5, 3 middle elements inspected) or low > high.",
                required_for_trace=True,
                conceptual=True,
            ),
        ],
        misconception_rules=[
            MisconceptionRule(
                code="linear_scan",
                title="Sequential / Linear Search Misconception",
                description="Checking elements one by one from index 0 instead of jumping to the middle.",
                remediation_focus="calculating the middle index first and comparing array[mid] with the target",
                recommendation_text="Practise computing the initial middle index and comparing it to eliminate half the array in one step.",
            ),
            MisconceptionRule(
                code="sorted_assumption_missing",
                title="Unclear Why Input Must Be Sorted",
                description="Not connecting sorted order to why one half can be discarded safely.",
                remediation_focus="why ascending sorted order guarantees all elements on one side are smaller or larger",
                recommendation_text="Review why Binary Search requires sorted order before eliminating half of the search range.",
            ),
            MisconceptionRule(
                code="mid_calculation_error",
                title="Middle Index Calculation Error",
                description="Miscomputing mid = floor((low + high) / 2) or using 1-based indexing or values instead of indices.",
                remediation_focus="how floor((low + high) / 2) computes the zero-based middle index",
                recommendation_text="Practise tracing the zero-based middle-index calculation mid = floor((low + high) / 2).",
            ),
            MisconceptionRule(
                code="index_value_confusion",
                title="Array Index vs Element Value Confusion",
                description="Confusing index positions (0..8) with the stored numbers (3..56).",
                remediation_focus="distinguishing zero-based index mid from the element stored at array[mid]",
                recommendation_text="Practise distinguishing array indices from element values when tracing array[mid].",
            ),
            MisconceptionRule(
                code="comparison_direction_error",
                title="Incorrect Comparison Direction",
                description="Moving left when target > array[mid] or moving right when target < array[mid].",
                remediation_focus="comparing target with array[mid] to decide which half can still contain the target",
                recommendation_text="Practise deciding whether the target lies to the left or right of array[mid].",
            ),
            MisconceptionRule(
                code="low_update_error",
                title="Incorrect low Boundary Update",
                description="Setting low = mid instead of mid + 1, or failing to update low.",
                remediation_focus="how low updates to mid + 1 after confirming array[mid] is smaller than the target",
                recommendation_text="Practise how low = mid + 1 narrows the right half during Binary Search.",
            ),
            MisconceptionRule(
                code="high_update_error",
                title="Incorrect high Boundary Update",
                description="Setting high = mid instead of mid - 1, or failing to update high.",
                remediation_focus="how high updates to mid - 1 after confirming array[mid] is greater than the target",
                recommendation_text="Practise how high = mid - 1 narrows the left half during Binary Search.",
            ),
            MisconceptionRule(
                code="termination_error",
                title="Incorrect Termination Reasoning",
                description="Stopping too early, skipping the single-element range low == high, or misunderstanding low <= high.",
                remediation_focus="why the search continues while low <= high and stops when found or low > high",
                recommendation_text="Practise tracing termination when low == high and when low > high.",
            ),
            MisconceptionRule(
                code="incomplete_trace_omission",
                title="Correct Direction With Incomplete Trace or Count",
                description="Understands early comparison or direction but omits remaining iterations, boundary updates, or inspection count.",
                remediation_focus="explicitly tracking low, high, mid, and inspected count through every remaining iteration",
                recommendation_text="Practise writing out every iteration's low, high, mid updates and counting inspected middle elements.",
            ),
        ],
        hint_templates=[
            HintTemplate(
                level=1,
                pedagogical_goal="Teach Step 1: calculating the first middle index, comparing array[mid] with 31, and updating low = mid + 1.",
                guidance=(
                    "Teach Step 1 like a course instructor: explain why we start at low = 0 and high = 8, "
                    "compute mid = floor((0 + 8) / 2) = 4 (array[4] = 23), compare 23 < 31 to eliminate the left half, "
                    "and update low = 5. Then invite the student to trace the next middle index from low = 5, high = 8."
                ),
                forbidden_reveals=["found at index 5", "3 middle elements inspected"],
            ),
            HintTemplate(
                level=2,
                pedagogical_goal="Teach Step 2: narrowing the right half (mid = 6, array[6] = 38 -> high = 5) and ask the student for the final step.",
                guidance=(
                    "Teach Step 2 clearly: with low = 5 and high = 8, mid = floor((5 + 8) / 2) = 6 gives array[6] = 38. "
                    "Since 31 < 38, discard the right half by setting high = 6 - 1 = 5. "
                    "Now ask the student what happens when low = 5 and high = 5, and how many middle elements in total were inspected."
                ),
                forbidden_reveals=["found at index 5", "3 middle elements inspected"],
            ),
        ],
        course_steps=[
            (
                "Lesson Step 1 — Halving from the Middle:\n"
                "Because the array is sorted, we don't scan from index 0. We start with low = 0 and high = 8, "
                "then jump to the middle: mid = floor((0 + 8) / 2) = 4, where array[4] = 23.\n"
                "Since target 31 > 23, every element at indices 0..4 is too small, so we discard the left half "
                "by updating low = 4 + 1 = 5 (keeping high = 8).\n\n"
                "Your turn for Step 2: Using low = 5 and high = 8, what is the next mid index, its value, and how do the bounds update?"
            ),
            (
                "Lesson Step 2 — Narrowing the Right Half:\n"
                "Continuing with low = 5 and high = 8, we compute mid = floor((5 + 8) / 2) = 6, where array[6] = 38.\n"
                "Since target 31 < 38, everything at index 6 and above is too large, so we discard the right half "
                "by setting high = 6 - 1 = 5 (keeping low = 5).\n\n"
                "Final check: Now low = 5 and high = 5. What happens in this iteration, at which index is 31 found, "
                "and how many middle elements in total were inspected?"
            ),
        ],
        extensions=[
            ExtensionActivity(
                extension_id="absent_target_trace",
                title="Trace an Absent Target",
                description=(
                    "Apply the same Binary Search rules to trace what happens when the target is "
                    "not present in a sorted array (for example, searching for 6 in [1, 4, 7, 10, 13]) "
                    "and observe how low > high signals termination."
                ),
                recommendation_text=(
                    "Next, try tracing Binary Search on a sorted array when the target is absent "
                    "(such as searching for 6 in [1, 4, 7, 10, 13]) to see how low > high terminates the search."
                ),
            ),
        ],
        sample_answers=[
            {
                "label": "fully_correct",
                "answer": (
                    "low = 0, high = 8. Iteration 1: mid = 4, array[4] = 23, 31 is greater, so low = 5. "
                    "Iteration 2: mid = 6, array[6] = 38, 31 is smaller, so high = 5. "
                    "Iteration 3: mid = 5, array[5] = 31, found at index 5. Three middle elements inspected."
                ),
            },
            {
                "label": "partially_correct",
                "answer": (
                    "The first mid is 4 and the value is 23. Since 31 is bigger I go right. "
                    "It ends at index 5."
                ),
            },
            {
                "label": "sequential_misconception",
                "answer": "Binary Search checks 3, 8, 12, 17, 23 and 31 one by one, so 6 elements are inspected.",
            },
        ],
        optional_coding_test_cases=[
            {"array": [3, 8, 12, 17, 23, 31, 38, 42, 56], "target": 31, "expected": 5},
            {"array": [2, 5, 9, 14, 18, 21, 27], "target": 2, "expected": 0},
            {"array": [2, 5, 9, 14, 18, 21, 27], "target": 27, "expected": 6},
            {"array": [1, 4, 7, 10, 13], "target": 6, "expected": -1},
            {"array": [], "target": 9, "expected": -1},
            {"array": [8], "target": 8, "expected": 0},
        ],
        starter_code={
            "python": (
                "def binary_search(arr, target):\n"
                "    low, high = 0, len(arr) - 1\n"
                "    while low <= high:\n"
                "        mid = (low + high) // 2\n"
                "        if arr[mid] == target:\n"
                "            return mid\n"
                "        elif arr[mid] < target:\n"
                "            low = mid + 1\n"
                "        else:\n"
                "            high = mid - 1\n"
                "    return -1\n\n"
                "print(binary_search([3, 8, 12, 17, 23, 31, 38, 42, 56], 31))\n"
            ),
            "javascript": (
                "function binarySearch(arr, target) {\n"
                "  let low = 0, high = arr.length - 1;\n"
                "  while (low <= high) {\n"
                "    const mid = Math.floor((low + high) / 2);\n"
                "    if (arr[mid] === target) return mid;\n"
                "    if (arr[mid] < target) low = mid + 1;\n"
                "    else high = mid - 1;\n"
                "  }\n"
                "  return -1;\n"
                "}\n"
                "console.log(binarySearch([3, 8, 12, 17, 23, 31, 38, 42, 56], 31));\n"
            ),
            "cpp": (
                "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
                "int main() {\n"
                "    vector<int> arr = {3, 8, 12, 17, 23, 31, 38, 42, 56};\n"
                "    int target = 31, low = 0, high = (int)arr.size() - 1, ans = -1;\n"
                "    while (low <= high) {\n"
                "        int mid = low + (high - low) / 2;\n"
                "        if (arr[mid] == target) { ans = mid; break; }\n"
                "        if (arr[mid] < target) low = mid + 1;\n"
                "        else high = mid - 1;\n"
                "    }\n"
                "    cout << ans << endl;\n"
                "    return 0;\n"
                "}\n"
            ),
            "java": (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                "        int[] arr = {3, 8, 12, 17, 23, 31, 38, 42, 56};\n"
                "        int target = 31, low = 0, high = arr.length - 1, ans = -1;\n"
                "        while (low <= high) {\n"
                "            int mid = low + (high - low) / 2;\n"
                "            if (arr[mid] == target) { ans = mid; break; }\n"
                "            if (arr[mid] < target) low = mid + 1;\n"
                "            else high = mid - 1;\n"
                "        }\n"
                "        System.out.println(ans);\n"
                "    }\n"
                "}\n"
            ),
        },
    )


class BinarySearchModule(LearningModule):
    """Competition-locked Binary Search module built on the reusable LearningModule contract."""

    def __init__(self) -> None:
        self._card = _build_concept_card()

    @property
    def module_id(self) -> str:
        return "binary_search"

    def get_concept_card(self) -> ConceptCard:
        return self._card

    def verify_claims(self, claimed_facts: dict[str, Any]) -> dict[str, Any]:
        return verify_binary_search_claims(
            BINARY_SEARCH_ARRAY,
            BINARY_SEARCH_TARGET,
            claimed_facts,
        ).model_dump()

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
            "array": list(BINARY_SEARCH_ARRAY),
            "target": BINARY_SEARCH_TARGET,
            "core_rules": list(self._card.core_rules),
            "important_points": list(self._card.important_points),
            "starter_code": dict(self._card.starter_code),
        }
