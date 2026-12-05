"""DSA Curriculum catalog definitions covering all 14 core areas (A-N)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ImplementationStatus = Literal["full", "guided", "catalog_only"]
Difficulty = Literal["beginner", "intermediate", "advanced"]


@dataclass(frozen=True)
class CategoryDef:
    category_id: str
    name: str
    description: str
    order_index: int
    icon: str


@dataclass(frozen=True)
class TopicDef:
    topic_id: str
    category_id: str
    title: str
    summary: str
    difficulty: Difficulty
    implementation_status: ImplementationStatus
    complexity_time: str
    complexity_space: str
    estimated_minutes: int
    order_index: int
    prerequisites: tuple[str, ...] = ()
    recommended_prerequisites: tuple[str, ...] = ()
    objectives: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    is_featured: bool = False
    featured_rank: int | None = None
    has_simulator: bool = False
    has_lesson: bool = False
    has_practice: bool = False
    has_assessment: bool = False
    has_deterministic_verification: bool = False
    extra_capabilities: dict[str, bool] = field(default_factory=dict)

    def capabilities_dict(self) -> dict[str, bool]:
        return {
            "lesson": self.has_lesson,
            "simulator": self.has_simulator,
            "visualization": self.has_simulator,
            "practice_problems": self.has_practice,
            "assessment": self.has_assessment,
            "tutor": True,
            "deterministic_verification": self.has_deterministic_verification,
            **self.extra_capabilities,
        }


CATEGORIES: list[CategoryDef] = [
    CategoryDef("foundations", "Foundations", "Core algorithmic thinking, asymptotic complexity, recursion, and mathematical prerequisites.", 1, "compass"),
    CategoryDef("arrays_strings", "Arrays and Strings", "Contiguous memory sequences, two pointers, sliding windows, prefix sums, and string patterns.", 2, "grid"),
    CategoryDef("searching", "Searching", "Linear search, featured Binary Search, bounds, rotated arrays, matrices, and ternary search.", 3, "search"),
    CategoryDef("sorting", "Sorting", "Comparison and non-comparison sorting algorithms, stability, and in-place vs out-of-place trade-offs.", 4, "arrow-up-down"),
    CategoryDef("hashing", "Hashing", "Hash functions, collision resolution, hash maps, hash sets, and O(1) average-time lookup patterns.", 5, "hash"),
    CategoryDef("linked_lists", "Linked Lists", "Pointer-based linear lists, reversal, cycle detection, and fast-slow pointer techniques.", 6, "link"),
    CategoryDef("stacks_queues", "Stacks and Queues", "LIFO stacks, FIFO queues, monotonic structures, priority queues, and expression parsing.", 7, "layers"),
    CategoryDef("trees", "Trees", "Hierarchical structures, traversals, BSTs, balanced AVL trees, LCA, and tree queries.", 8, "git-branch"),
    CategoryDef("heaps", "Heaps", "Binary heaps, heapify construction, Top-K patterns, and K-way merging.", 9, "triangle"),
    CategoryDef("graphs", "Graphs", "Graph representations, BFS/DFS traversals, shortest paths, MSTs, topological sort, and DSU.", 10, "share-2"),
    CategoryDef("greedy", "Greedy Algorithms", "Locally optimal choices, exchange arguments, interval scheduling, and Huffman coding.", 11, "zap"),
    CategoryDef("backtracking", "Backtracking", "Systematic state-space exploration with pruning for permutations, subsets, N-Queens, and Sudoku.", 12, "corner-up-left"),
    CategoryDef("dynamic_programming", "Dynamic Programming", "Overlapping subproblems, optimal substructure, memoization, tabulation, and 1D/2D DP patterns.", 13, "table"),
    CategoryDef("tries_advanced", "Tries and Advanced Structures", "Prefix trees, segment trees, lazy propagation, Fenwick trees, sparse tables, and advanced structures.", 14, "cpu"),
]


def _full(
    topic_id: str,
    category_id: str,
    title: str,
    summary: str,
    difficulty: Difficulty,
    complexity_time: str,
    complexity_space: str,
    estimated_minutes: int,
    order_index: int,
    *,
    prerequisites: tuple[str, ...] = (),
    recommended_prerequisites: tuple[str, ...] = (),
    objectives: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
    is_featured: bool = False,
    featured_rank: int | None = None,
    has_deterministic_verification: bool = False,
) -> TopicDef:
    return TopicDef(
        topic_id=topic_id,
        category_id=category_id,
        title=title,
        summary=summary,
        difficulty=difficulty,
        implementation_status="full",
        complexity_time=complexity_time,
        complexity_space=complexity_space,
        estimated_minutes=estimated_minutes,
        order_index=order_index,
        prerequisites=prerequisites,
        recommended_prerequisites=recommended_prerequisites,
        objectives=objectives or (f"Understand {title}, trace its execution step by step, and analyze its complexity.",),
        tags=tags,
        is_featured=is_featured,
        featured_rank=featured_rank,
        has_simulator=True,
        has_lesson=True,
        has_practice=True,
        has_assessment=True,
        has_deterministic_verification=has_deterministic_verification,
    )


def _guided(
    topic_id: str,
    category_id: str,
    title: str,
    summary: str,
    difficulty: Difficulty,
    complexity_time: str,
    complexity_space: str,
    estimated_minutes: int,
    order_index: int,
    *,
    prerequisites: tuple[str, ...] = (),
    recommended_prerequisites: tuple[str, ...] = (),
    objectives: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
    is_featured: bool = False,
    featured_rank: int | None = None,
    has_practice: bool = True,
) -> TopicDef:
    return TopicDef(
        topic_id=topic_id,
        category_id=category_id,
        title=title,
        summary=summary,
        difficulty=difficulty,
        implementation_status="guided",
        complexity_time=complexity_time,
        complexity_space=complexity_space,
        estimated_minutes=estimated_minutes,
        order_index=order_index,
        prerequisites=prerequisites,
        recommended_prerequisites=recommended_prerequisites,
        objectives=objectives or (f"Explain {title}, analyze its time/space complexity, and apply it to DSA problems.",),
        tags=tags,
        is_featured=is_featured,
        featured_rank=featured_rank,
        has_simulator=False,
        has_lesson=True,
        has_practice=has_practice,
        has_assessment=True,
        has_deterministic_verification=False,
    )


def _catalog(
    topic_id: str,
    category_id: str,
    title: str,
    summary: str,
    difficulty: Difficulty,
    complexity_time: str,
    complexity_space: str,
    estimated_minutes: int,
    order_index: int,
    *,
    prerequisites: tuple[str, ...] = (),
    objectives: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> TopicDef:
    return TopicDef(
        topic_id=topic_id,
        category_id=category_id,
        title=title,
        summary=summary,
        difficulty=difficulty,
        implementation_status="catalog_only",
        complexity_time=complexity_time,
        complexity_space=complexity_space,
        estimated_minutes=estimated_minutes,
        order_index=order_index,
        prerequisites=prerequisites,
        objectives=objectives or (f"Understand the motivation, invariants, and complexity of {title}.",),
        tags=tags,
        has_simulator=False,
        has_lesson=False,
        has_practice=False,
        has_assessment=False,
        has_deterministic_verification=False,
    )


TOPICS: list[TopicDef] = [
    # =========================================================================
    # A. Foundations
    # =========================================================================
    _guided(
        "intro_dsa", "foundations", "Introduction to Data Structures and Algorithms",
        "Understand what data structures and algorithms are, why organizing data matters, and how trade-offs shape software.",
        "beginner", "Conceptual", "Conceptual", 15, 1,
        objectives=(
            "Define data structures and algorithms in practical problem-solving terms.",
            "Explain why choosing the right representation reduces computation drastically.",
        ),
        tags=("foundations", "intro", "overview"), has_practice=False,
    ),
    _catalog(
        "algorithm_analysis", "foundations", "Algorithm Analysis",
        "Measure algorithm growth independently of hardware using operation counts and asymptotic analysis.",
        "beginner", "Conceptual", "Conceptual", 15, 2,
        prerequisites=("intro_dsa",), tags=("analysis", "foundations"),
    ),
    _guided(
        "time_complexity", "foundations", "Time Complexity",
        "Count dominant operations as a function of input size n to predict scalability.",
        "beginner", "O(1) .. O(2^n)", "Conceptual", 20, 3,
        prerequisites=("algorithm_analysis",),
        objectives=(
            "Identify constant, logarithmic, linear, linearithmic, quadratic, and exponential growth rates.",
            "Estimate operation counts for loops and nested loops.",
        ),
        tags=("complexity", "runtime"), has_practice=False,
    ),
    _guided(
        "space_complexity", "foundations", "Space Complexity",
        "Distinguish input space from auxiliary space including variables, data structures, and recursion call stacks.",
        "beginner", "Conceptual", "O(1) .. O(n)", 15, 4,
        prerequisites=("algorithm_analysis",),
        objectives=(
            "Differentiate auxiliary space from total space.",
            "Account for call-stack frames in recursive algorithms.",
        ),
        tags=("complexity", "memory", "space"), has_practice=False,
    ),
    _guided(
        "big_o_notation", "foundations", "Big O Notation",
        "Formalize upper-bound asymptotic growth by dropping constants and lower-order terms.",
        "beginner", "Asymptotic Upper Bound", "Conceptual", 20, 5,
        prerequisites=("time_complexity", "space_complexity"),
        objectives=(
            "Simplify polynomial and logarithmic expressions into Big-O classes.",
            "Recognize why Big-O ignores constant factors yet constants still matter in practice.",
        ),
        tags=("big-o", "asymptotics"), has_practice=False,
    ),
    _catalog(
        "asymptotic_cases", "foundations", "Best, Average, and Worst Cases",
        "Compare best-case (Omega), expected/average-case, and worst-case (Big-O) inputs for algorithms.",
        "beginner", "Case Analysis", "Conceptual", 15, 6,
        prerequisites=("big_o_notation",), tags=("best-case", "worst-case"),
    ),
    _full(
        "recursion", "foundations", "Recursion",
        "Solve problems by breaking them into smaller self-similar subproblems with explicit base cases and call-stack unwinding.",
        "beginner", "O(b^d) or O(n)", "O(d) call stack", 25, 7,
        prerequisites=("intro_dsa", "space_complexity"),
        objectives=(
            "Identify the base case and recursive step in any recursive function.",
            "Trace call-stack frames as they push and unwind.",
            "Explain stack overflow risk and recursion vs iteration trade-offs.",
        ),
        tags=("recursion", "call-stack", "base-case"),
    ),
    _catalog(
        "iteration", "foundations", "Iteration",
        "Express repeated computation with loops and explicit state variables, often achieving O(1) auxiliary space.",
        "beginner", "Depends on loop", "O(1) typical", 15, 8,
        prerequisites=("intro_dsa",), tags=("loops", "iteration"),
    ),
    _catalog(
        "math_foundations_dsa", "foundations", "Mathematical Foundations for DSA",
        "Logarithms, summations, modular arithmetic, combinatorics, and powers of two essential for DSA analysis.",
        "beginner", "Logarithms & Sums", "Conceptual", 25, 9,
        prerequisites=("big_o_notation",), tags=("math", "logarithms", "modular"),
    ),

    # =========================================================================
    # B. Arrays and Strings
    # =========================================================================
    _guided(
        "arrays", "arrays_strings", "Arrays",
        "Contiguous fixed-size memory blocks providing O(1) random access by index and O(n) mid-array insertions.",
        "beginner", "O(1) access · O(n) insert", "O(n)", 20, 1,
        prerequisites=("big_o_notation",),
        objectives=(
            "Explain why array indexing is O(1) via contiguous address arithmetic.",
            "Compare read, update, append, insert, and delete costs.",
        ),
        tags=("arrays", "contiguous", "indexing"),
    ),
    _catalog(
        "dynamic_arrays", "arrays_strings", "Dynamic Arrays",
        "Resizable arrays (Python list, C++ vector, JS Array) using doubling capacity for amortized O(1) append.",
        "beginner", "O(1) amortized append", "O(n)", 20, 2,
        prerequisites=("arrays",), tags=("dynamic-array", "amortized"),
    ),
    _catalog(
        "strings", "arrays_strings", "Strings",
        "Character sequences, immutability trade-offs, ASCII/Unicode encoding, and common manipulation patterns.",
        "beginner", "O(n) operations", "O(n)", 20, 3,
        prerequisites=("arrays",), tags=("strings", "immutability"),
    ),
    _catalog(
        "multidimensional_arrays", "arrays_strings", "Multidimensional Arrays",
        "2D matrices, row-major vs column-major traversal, boundary checks, and grid coordinate patterns.",
        "beginner", "O(R * C)", "O(R * C)", 20, 4,
        prerequisites=("arrays",), tags=("matrix", "2d-array", "grid"),
    ),
    _catalog(
        "array_manipulation", "arrays_strings", "Array Manipulation",
        "In-place reversal, cyclic rotation, partitioning, and index-mapping techniques.",
        "beginner", "O(n)", "O(1)", 20, 5,
        prerequisites=("arrays",), tags=("in-place", "rotation"),
    ),
    _full(
        "two_pointers", "arrays_strings", "Two Pointers",
        "Use two coordinated indices moving across an array or string to eliminate nested brute-force loops.",
        "beginner", "O(n)", "O(1)", 25, 6,
        prerequisites=("arrays",),
        objectives=(
            "Recognize opposite-ends vs same-direction two-pointer patterns.",
            "Prove why sorted two-sum discards an entire row/column in one pointer move.",
            "Trace left and right pointer updates deterministically.",
        ),
        tags=("two-pointers", "sorted", "in-place"),
        is_featured=True, featured_rank=2,
    ),
    _full(
        "sliding_window", "arrays_strings", "Sliding Window",
        "Maintain an incremental window over contiguous subarrays/substrings in O(n) time without recomputing from scratch.",
        "beginner", "O(n)", "O(1) or O(k)", 25, 7,
        prerequisites=("arrays", "two_pointers"),
        objectives=(
            "Update fixed-size window state by subtracting outgoing and adding incoming elements.",
            "Distinguish fixed-size windows from variable-size expand/shrink windows.",
        ),
        tags=("sliding-window", "subarray", "contiguous"),
        is_featured=True, featured_rank=3,
    ),
    _guided(
        "prefix_sums", "arrays_strings", "Prefix Sums",
        "Precompute cumulative sums so any contiguous range sum query [l..r] answers in O(1) time.",
        "beginner", "O(n) build · O(1) query", "O(n)", 20, 8,
        prerequisites=("arrays",),
        objectives=(
            "Construct a prefix sum array and query range [l..r] using prefix[r+1] - prefix[l].",
            "Combine prefix sums with hash maps for subarray sum problems.",
        ),
        tags=("prefix-sum", "range-query"),
    ),
    _catalog(
        "difference_arrays", "arrays_strings", "Difference Arrays",
        "Perform O(1) range-add updates on an array and reconstruct final values in a single O(n) prefix pass.",
        "intermediate", "O(1) update · O(n) build", "O(n)", 20, 9,
        prerequisites=("prefix_sums",), tags=("difference-array", "range-update"),
    ),
    _guided(
        "kadanes_algorithm", "arrays_strings", "Kadane's Algorithm",
        "Find the maximum contiguous subarray sum in O(n) time and O(1) space by deciding when to extend vs restart.",
        "intermediate", "O(n)", "O(1)", 20, 10,
        prerequisites=("arrays", "prefix_sums"),
        objectives=(
            "Explain the invariant current_sum = max(num, current_sum + num).",
            "Handle all-negative arrays accurately.",
        ),
        tags=("kadane", "subarray", "dp-pattern"),
    ),
    _catalog(
        "frequency_counting", "arrays_strings", "Frequency Counting",
        "Count occurrences of elements or characters using fixed alphabets or frequency tables.",
        "beginner", "O(n)", "O(k)", 15, 11,
        prerequisites=("arrays", "strings"), tags=("frequency", "counting"),
    ),
    _catalog(
        "subarrays_subsequences", "arrays_strings", "Subarrays and Subsequences",
        "Distinguish contiguous subarrays (O(n^2)) from non-contiguous subsequences (O(2^n)) and choose matching techniques.",
        "beginner", "Problem dependent", "Problem dependent", 20, 12,
        prerequisites=("arrays", "recursion"), tags=("subarray", "subsequence"),
    ),

    # =========================================================================
    # C. Searching (Binary Search Featured #1)
    # =========================================================================
    _full(
        "linear_search", "searching", "Linear Search",
        "Sequentially inspect elements from index 0 until the target is found or the collection ends.",
        "beginner", "O(n)", "O(1)", 15, 1,
        prerequisites=("arrays",),
        objectives=(
            "Trace sequential index inspection on sorted and unsorted arrays.",
            "Compare Linear Search O(n) with Binary Search O(log n) to understand when sorting pays off.",
        ),
        tags=("searching", "linear", "baseline"),
    ),
    _full(
        "binary_search", "searching", "Binary Search",
        "Halve the search interval in a sorted collection on every comparison to locate targets in O(log n) time.",
        "beginner", "O(log n)", "O(1) iterative", 30, 2,
        prerequisites=("arrays", "linear_search", "math_foundations_dsa"),
        objectives=(
            "Explain why Binary Search requires a monotonic/sorted invariant to safely discard half the range.",
            "Compute mid = low + (high - low) // 2 accurately using zero-based indices.",
            "Update low = mid + 1 and high = mid - 1 without off-by-one bugs or infinite loops.",
            "Trace termination when target is found or when low > high.",
        ),
        tags=("binary-search", "divide-and-conquer", "sorted", "featured"),
        is_featured=True, featured_rank=1,
        has_deterministic_verification=True,
    ),
    _full(
        "lower_upper_bound", "searching", "Lower Bound and Upper Bound",
        "Use boundary-preserving Binary Search to find the first index >= target (lower bound) or > target (upper bound) with duplicates.",
        "intermediate", "O(log n)", "O(1)", 25, 3,
        prerequisites=("binary_search",),
        objectives=(
            "Modify Binary Search to keep searching left/right when duplicates exist.",
            "Compute insertion index and frequency counts using lower_bound and upper_bound.",
        ),
        tags=("binary-search", "bounds", "duplicates"),
    ),
    _guided(
        "binary_search_on_answer", "searching", "Binary Search on Answer",
        "Apply Binary Search over a monotonic solution space [min_ans, max_ans] paired with a feasibility predicate.",
        "intermediate", "O(n log M)", "O(1)", 30, 4,
        prerequisites=("binary_search", "lower_upper_bound"),
        objectives=(
            "Identify monotonic feasibility predicates f(x) -> bool.",
            "Bound the answer space safely and converge on the minimum/maximum valid answer.",
        ),
        tags=("binary-search", "parametric-search", "optimization"),
    ),
    _guided(
        "search_rotated_sorted_array", "searching", "Search in Rotated Sorted Array",
        "Adapt Binary Search by determining which half of a rotated sorted array remains strictly sorted at each step.",
        "intermediate", "O(log n)", "O(1)", 25, 5,
        prerequisites=("binary_search",),
        objectives=(
            "Detect whether [low..mid] or [mid..high] is sorted in each iteration.",
            "Determine whether target falls inside the sorted half to discard half the array.",
        ),
        tags=("binary-search", "rotated-array"),
    ),
    _catalog(
        "search_2d_matrix", "searching", "Search in Two-Dimensional Matrices",
        "Search sorted 2D matrices using flattened O(log(R*C)) binary search or staircase O(R + C) elimination.",
        "intermediate", "O(log(R*C)) or O(R+C)", "O(1)", 25, 6,
        prerequisites=("binary_search", "multidimensional_arrays"),
        tags=("binary-search", "matrix", "2d"),
    ),
    _catalog(
        "ternary_search", "searching", "Ternary Search",
        "Find the extremum of a unimodal function by trisecting the interval into three parts.",
        "advanced", "O(log3 n)", "O(1)", 20, 7,
        prerequisites=("binary_search",), tags=("unimodal", "trisect"),
    ),

    # =========================================================================
    # D. Sorting
    # =========================================================================
    _full(
        "bubble_sort", "sorting", "Bubble Sort",
        "Repeatedly compare and swap adjacent out-of-order pairs so the largest unsorted element bubbles to the end each pass.",
        "beginner", "O(n^2) avg/worst · O(n) best", "O(1)", 20, 1,
        prerequisites=("arrays",),
        objectives=(
            "Trace adjacent comparisons and swaps pass by pass.",
            "Explain early-exit optimization and why Bubble Sort is stable and in-place.",
        ),
        tags=("sorting", "bubble-sort", "stable", "in-place"),
    ),
    _full(
        "selection_sort", "sorting", "Selection Sort",
        "Repeatedly select the minimum element from the unsorted suffix and swap it into the next sorted position.",
        "beginner", "O(n^2)", "O(1)", 20, 2,
        prerequisites=("arrays",),
        objectives=(
            "Trace min-index selection across passes and count swaps (at most n-1).",
            "Explain why standard Selection Sort is not stable.",
        ),
        tags=("sorting", "selection-sort", "in-place"),
    ),
    _full(
        "insertion_sort", "sorting", "Insertion Sort",
        "Grow a sorted prefix one element at a time by shifting larger elements right and inserting the current key.",
        "beginner", "O(n^2) worst · O(n) nearly-sorted", "O(1)", 20, 3,
        prerequisites=("arrays",),
        objectives=(
            "Trace key extraction and rightward shifting on small or nearly sorted arrays.",
            "Explain why Insertion Sort excels on small or nearly sorted inputs.",
        ),
        tags=("sorting", "insertion-sort", "adaptive", "stable"),
    ),
    _full(
        "merge_sort", "sorting", "Merge Sort",
        "Divide the array into halves recursively and merge sorted subarrays in guaranteed O(n log n) time.",
        "intermediate", "O(n log n)", "O(n)", 30, 4,
        prerequisites=("recursion", "two_pointers"),
        objectives=(
            "Trace the divide phase and two-pointer merge phase.",
            "Analyze why Merge Sort takes O(n log n) worst-case time and O(n) auxiliary space.",
        ),
        tags=("sorting", "merge-sort", "divide-and-conquer", "stable"),
        is_featured=True, featured_rank=4,
    ),
    _full(
        "quick_sort", "sorting", "Quick Sort",
        "Choose a pivot, partition elements around it into smaller and larger regions, and recursively sort both partitions.",
        "intermediate", "O(n log n) avg · O(n^2) worst", "O(log n) avg stack", 30, 5,
        prerequisites=("recursion", "two_pointers"),
        objectives=(
            "Trace Lomuto/Hoare partitioning around a chosen pivot.",
            "Explain pivot selection impact on average vs worst-case complexity.",
        ),
        tags=("sorting", "quick-sort", "partition", "divide-and-conquer"),
    ),
    _catalog(
        "heap_sort", "sorting", "Heap Sort",
        "Build a max-heap in O(n) and repeatedly extract the maximum element for guaranteed O(n log n) in-place sorting.",
        "intermediate", "O(n log n)", "O(1)", 25, 6,
        prerequisites=("heapify", "selection_sort"), tags=("sorting", "heap"),
    ),
    _catalog(
        "counting_sort", "sorting", "Counting Sort",
        "Sort bounded integer keys in linear time O(n + k) by counting frequencies and computing prefix positions.",
        "intermediate", "O(n + k)", "O(n + k)", 20, 7,
        prerequisites=("frequency_counting", "prefix_sums"), tags=("sorting", "non-comparison", "linear"),
    ),
    _catalog(
        "radix_sort", "sorting", "Radix Sort",
        "Sort multi-digit integers or fixed-length strings digit by digit from least to most significant using a stable subroutine.",
        "intermediate", "O(d * (n + b))", "O(n + b)", 25, 8,
        prerequisites=("counting_sort", "sorting_stability"), tags=("sorting", "radix", "non-comparison"),
    ),
    _catalog(
        "bucket_sort", "sorting", "Bucket Sort",
        "Distribute uniformly spread values into buckets, sort each bucket, and concatenate results in O(n) expected time.",
        "intermediate", "O(n) avg · O(n^2) worst", "O(n + k)", 20, 9,
        prerequisites=("insertion_sort",), tags=("sorting", "buckets"),
    ),
    _catalog(
        "sorting_stability", "sorting", "Sorting Stability",
        "Understand why preserving relative order of equal keys matters for multi-key and radix sorting.",
        "beginner", "Property", "Conceptual", 15, 10,
        prerequisites=("bubble_sort", "merge_sort"), tags=("sorting", "stability"),
    ),
    _catalog(
        "inplace_vs_outplace_sorting", "sorting", "In-place vs Out-of-place Sorting",
        "Evaluate O(1) / O(log n) auxiliary memory sorting vs algorithms requiring O(n) temporary buffers.",
        "beginner", "Property", "O(1) vs O(n)", 15, 11,
        prerequisites=("merge_sort", "quick_sort"), tags=("sorting", "space-complexity"),
    ),

    # =========================================================================
    # E. Hashing
    # =========================================================================
    _guided(
        "hash_tables", "hashing", "Hash Tables",
        "Store key-value pairs in bucket arrays indexed by hash functions for O(1) average lookup, insertion, and deletion.",
        "beginner", "O(1) avg · O(n) worst", "O(n)", 25, 1,
        prerequisites=("arrays",),
        objectives=(
            "Explain how hash(key) % capacity maps arbitrary keys to bucket indices.",
            "Analyze load factor, rehashing, and worst-case collision degradation.",
        ),
        tags=("hashing", "hash-table", "lookup"),
    ),
    _guided(
        "hash_maps", "hashing", "Hash Maps",
        "Use key-value dictionaries to solve complement lookups, caching, and index mapping in O(n) time.",
        "beginner", "O(1) avg per op", "O(n)", 20, 2,
        prerequisites=("hash_tables",),
        objectives=(
            "Trade O(n) space for O(1) complement lookups (e.g. Two Sum).",
            "Choose between hash maps and sorting/two-pointers based on constraints.",
        ),
        tags=("hash-map", "dictionary", "two-sum"),
    ),
    _catalog(
        "hash_sets", "hashing", "Hash Sets",
        "Maintain unique collections with O(1) average membership testing and deduplication.",
        "beginner", "O(1) avg per op", "O(n)", 15, 3,
        prerequisites=("hash_tables",), tags=("hash-set", "membership"),
    ),
    _catalog(
        "hash_functions", "hashing", "Hash Functions",
        "Design deterministic, uniform, fast hash functions and understand avalanche and rolling hashes.",
        "intermediate", "O(len(key))", "O(1)", 20, 4,
        prerequisites=("hash_tables", "math_foundations_dsa"), tags=("hash-function", "rolling-hash"),
    ),
    _catalog(
        "collision_handling", "hashing", "Collision Handling",
        "Compare separate chaining with open addressing (linear probing, quadratic probing, double hashing).",
        "intermediate", "O(1) avg at low load", "O(n)", 25, 5,
        prerequisites=("hash_tables",), tags=("chaining", "open-addressing", "probing"),
    ),
    _catalog(
        "frequency_maps", "hashing", "Frequency Maps",
        "Use hash maps to count occurrences of arbitrary keys for anagrams, majority elements, and top-k frequencies.",
        "beginner", "O(n)", "O(k)", 15, 6,
        prerequisites=("hash_maps", "frequency_counting"), tags=("frequency", "anagrams"),
    ),
    _catalog(
        "hashing_problems", "hashing", "Hashing-Based Problems",
        "Combine hash maps with prefix sums, sliding windows, and canonical grouping keys.",
        "intermediate", "O(n)", "O(n)", 25, 7,
        prerequisites=("hash_maps", "prefix_sums"), tags=("hashing", "patterns"),
    ),

    # =========================================================================
    # F. Linked Lists
    # =========================================================================
    _full(
        "singly_linked_lists", "linked_lists", "Singly Linked Lists",
        "Chain nodes via next pointers to enable O(1) head insertion/deletion without contiguous reallocation.",
        "beginner", "O(1) head op · O(n) search", "O(n)", 20, 1,
        prerequisites=("arrays",),
        objectives=(
            "Compare linked list pointer traversal with array random indexing.",
            "Trace head, tail, and next pointer invariants safely.",
        ),
        tags=("linked-list", "pointers", "nodes"),
    ),
    _catalog(
        "doubly_linked_lists", "linked_lists", "Doubly Linked Lists",
        "Maintain prev and next pointers per node for O(1) deletion given a node reference and LRU caches.",
        "beginner", "O(1) insert/delete at node", "O(n)", 20, 2,
        prerequisites=("singly_linked_lists",), tags=("doubly-linked-list", "lru"),
    ),
    _catalog(
        "circular_linked_lists", "linked_lists", "Circular Linked Lists",
        "Link the tail back to the head for round-robin scheduling and cyclic buffers.",
        "beginner", "O(1) tail/head link", "O(n)", 15, 3,
        prerequisites=("singly_linked_lists",), tags=("circular-list", "round-robin"),
    ),
    _full(
        "linked_list_insertion_deletion", "linked_lists", "Linked List Insertion and Deletion",
        "Rewire predecessor pointers safely using dummy head nodes to handle head, middle, and tail edge cases.",
        "beginner", "O(n) by pos · O(1) at pointer", "O(1) aux", 20, 4,
        prerequisites=("singly_linked_lists",),
        objectives=(
            "Explain how dummy sentinel nodes eliminate special cases at the head.",
            "Trace insertion and deletion without losing node references.",
        ),
        tags=("linked-list", "insertion", "deletion"),
    ),
    _full(
        "linked_list_reversal", "linked_lists", "Reversing a Linked List",
        "Use prev, curr, and next pointers to reverse links in-place in O(n) time and O(1) space.",
        "intermediate", "O(n)", "O(1)", 25, 5,
        prerequisites=("singly_linked_lists", "linked_list_insertion_deletion"),
        objectives=(
            "Explain why nxt = curr.next must be saved before setting curr.next = prev.",
            "Trace all pointer transitions and return prev as the new head.",
        ),
        tags=("linked-list", "reversal", "in-place"),
    ),
    _catalog(
        "fast_slow_pointers", "linked_lists", "Fast and Slow Pointers",
        "Move two pointers at speeds 1x and 2x to find the middle node or k-th node from end in a single pass.",
        "intermediate", "O(n)", "O(1)", 20, 6,
        prerequisites=("singly_linked_lists", "two_pointers"), tags=("tortoise-hare", "middle-node"),
    ),
    _catalog(
        "linked_list_cycle_detection", "linked_lists", "Cycle Detection in Linked Lists",
        "Apply Floyd's cycle-finding algorithm to detect cycles and locate the cycle entry node in O(1) space.",
        "intermediate", "O(n)", "O(1)", 25, 7,
        prerequisites=("fast_slow_pointers",), tags=("floyd", "cycle-detection"),
    ),
    _catalog(
        "merging_linked_lists", "linked_lists", "Merging Linked Lists",
        "Splice two sorted linked lists in-place using a dummy tail pointer without allocating new nodes.",
        "beginner", "O(n + m)", "O(1)", 20, 8,
        prerequisites=("linked_list_insertion_deletion",), tags=("merge", "sorted-lists"),
    ),

    # =========================================================================
    # G. Stacks and Queues
    # =========================================================================
    _full(
        "stacks", "stacks_queues", "Stacks",
        "Last-In, First-Out (LIFO) container supporting O(1) push, pop, and peek operations.",
        "beginner", "O(1) push/pop/peek", "O(n)", 20, 1,
        prerequisites=("arrays",),
        objectives=(
            "Trace LIFO push, pop, and peek sequences.",
            "Identify underflow/overflow conditions and real-world uses (call stack, undo).",
        ),
        tags=("stack", "lifo"),
    ),
    _full(
        "queues", "stacks_queues", "Queues",
        "First-In, First-Out (FIFO) container supporting O(1) enqueue at rear and dequeue at front.",
        "beginner", "O(1) enqueue/dequeue", "O(n)", 20, 2,
        prerequisites=("arrays", "singly_linked_lists"),
        objectives=(
            "Trace FIFO ordering through enqueue and dequeue operations.",
            "Explain why shifting an array on pop(0) is O(n) vs O(1) with a ring buffer or linked queue.",
        ),
        tags=("queue", "fifo"),
    ),
    _catalog(
        "circular_queues", "stacks_queues", "Circular Queues",
        "Use modular wrap-around indices (rear + 1) % capacity in a fixed array for O(1) bounded FIFO queues.",
        "beginner", "O(1)", "O(k)", 20, 3,
        prerequisites=("queues",), tags=("ring-buffer", "circular-queue"),
    ),
    _catalog(
        "deques", "stacks_queues", "Deques",
        "Double-ended queues enabling O(1) insertion and removal at both front and back.",
        "beginner", "O(1) both ends", "O(n)", 15, 4,
        prerequisites=("stacks", "queues"), tags=("deque",),
    ),
    _catalog(
        "monotonic_stacks", "stacks_queues", "Monotonic Stacks",
        "Maintain strictly increasing or decreasing stack order to answer nearest greater/smaller queries in O(n) amortized time.",
        "intermediate", "O(n) amortized", "O(n)", 25, 5,
        prerequisites=("stacks",), tags=("monotonic-stack", "amortized"),
    ),
    _catalog(
        "monotonic_queues", "stacks_queues", "Monotonic Queues",
        "Use a monotonic deque to compute sliding window maximums and minimums in O(n) total time.",
        "intermediate", "O(n)", "O(k)", 25, 6,
        prerequisites=("deques", "sliding_window"), tags=("monotonic-queue", "sliding-window-max"),
    ),
    _catalog(
        "priority_queues", "stacks_queues", "Priority Queues",
        "Abstract data type retrieving the highest or lowest priority element efficiently, typically backed by a binary heap.",
        "intermediate", "O(log n) push/pop", "O(n)", 20, 7,
        prerequisites=("queues",), tags=("priority-queue", "heap"),
    ),
    _full(
        "expression_evaluation", "stacks_queues", "Expression Evaluation & Valid Parentheses",
        "Use LIFO stacks to validate nested parentheses and evaluate postfix/infix expressions.",
        "beginner", "O(n)", "O(n)", 25, 8,
        prerequisites=("stacks",),
        objectives=(
            "Explain why bracket counting fails on interleaved expressions like '([)]' while LIFO succeeds.",
            "Trace push and matched pop operations step by step.",
        ),
        tags=("stack", "parentheses", "expressions"),
    ),
    _catalog(
        "next_greater_element", "stacks_queues", "Next Greater Element",
        "Resolve the next greater element for every index in a single pass using a decreasing monotonic stack.",
        "intermediate", "O(n)", "O(n)", 20, 9,
        prerequisites=("monotonic_stacks",), tags=("monotonic-stack", "nge"),
    ),

    # =========================================================================
    # H. Trees
    # =========================================================================
    _catalog(
        "tree_fundamentals", "trees", "Tree Fundamentals",
        "Rooted acyclic hierarchies: nodes, edges, parents, children, leaves, subtrees, height, and depth.",
        "beginner", "O(V) traversal", "O(V)", 15, 1,
        prerequisites=("recursion",), tags=("trees", "hierarchy"),
    ),
    _catalog(
        "binary_trees", "trees", "Binary Trees",
        "Trees where each node has at most two children (left, right); full, complete, and perfect tree properties.",
        "beginner", "O(V)", "O(V)", 20, 2,
        prerequisites=("tree_fundamentals",), tags=("binary-tree",),
    ),
    _guided(
        "binary_search_trees", "trees", "Binary Search Trees",
        "Ordered binary trees satisfying left < node < right for O(h) search, insertion, and deletion.",
        "intermediate", "O(log n) avg · O(n) skewed", "O(h)", 25, 3,
        prerequisites=("binary_trees", "binary_search"),
        objectives=(
            "Maintain the BST ordering invariant across search and insertion.",
            "Explain why inorder traversal of a BST yields sorted order and how skew degrades performance.",
        ),
        tags=("bst", "search-tree"),
    ),
    _catalog(
        "tree_representation", "trees", "Tree Representation",
        "Represent trees via linked node objects, parent arrays, or heap-style index arithmetic (2i+1, 2i+2).",
        "beginner", "O(V)", "O(V)", 15, 4,
        prerequisites=("binary_trees",), tags=("representation",),
    ),
    _full(
        "preorder_traversal", "trees", "Preorder Traversal",
        "Visit Root -> Left -> Right depth-first using recursion or an explicit stack.",
        "intermediate", "O(V)", "O(h)", 20, 5,
        prerequisites=("binary_trees", "recursion", "stacks"),
        objectives=(
            "Trace Root -> Left -> Right visits and call-stack backtracking.",
            "Apply preorder traversal to tree serialization and cloning.",
        ),
        tags=("tree", "dfs", "preorder"),
    ),
    _full(
        "inorder_traversal", "trees", "Inorder Traversal",
        "Visit Left -> Root -> Right depth-first to extract sorted keys from a Binary Search Tree.",
        "intermediate", "O(V)", "O(h)", 20, 6,
        prerequisites=("binary_trees", "recursion"),
        objectives=(
            "Trace Left -> Root -> Right visits on a binary tree.",
            "Explain why inorder traversal visits BST keys in ascending order.",
        ),
        tags=("tree", "dfs", "inorder", "bst"),
    ),
    _full(
        "postorder_traversal", "trees", "Postorder Traversal",
        "Visit Left -> Right -> Root depth-first so children finish before their parent (bottom-up tree computation).",
        "intermediate", "O(V)", "O(h)", 20, 7,
        prerequisites=("binary_trees", "recursion"),
        objectives=(
            "Trace Left -> Right -> Root visits accurately.",
            "Identify problems needing child results first (tree height, subtree sum, deletion).",
        ),
        tags=("tree", "dfs", "postorder"),
    ),
    _full(
        "level_order_traversal", "trees", "Level Order Traversal",
        "Traverse a tree level by level from root downward using a FIFO queue.",
        "intermediate", "O(V)", "O(W) max width", 20, 8,
        prerequisites=("binary_trees", "queues"),
        objectives=(
            "Use queue size snapshots to group nodes by depth level.",
            "Compare breadth-first level order with depth-first traversals.",
        ),
        tags=("tree", "bfs", "level-order"),
    ),
    _catalog(
        "tree_height_depth", "trees", "Tree Height and Depth",
        "Compute node depth from root and subtree height bottom-up in O(V) time.",
        "beginner", "O(V)", "O(h)", 15, 9,
        prerequisites=("postorder_traversal",), tags=("height", "depth"),
    ),
    _catalog(
        "balanced_trees", "trees", "Balanced Trees",
        "Keep height bounded at O(log n) to prevent worst-case O(n) BST degradation.",
        "intermediate", "O(log n) ops", "O(n)", 20, 10,
        prerequisites=("binary_search_trees", "tree_height_depth"), tags=("balanced-tree",),
    ),
    _catalog(
        "avl_trees", "trees", "AVL Trees",
        "Self-balancing BSTs enforcing |height(L) - height(R)| <= 1 via LL, RR, LR, and RL rotations.",
        "advanced", "O(log n) guaranteed", "O(n)", 30, 11,
        prerequisites=("balanced_trees",), tags=("avl", "rotations"),
    ),
    _catalog(
        "tree_segment_trees", "trees", "Segment Trees (Tree Perspective)",
        "Binary tree over array intervals supporting O(log n) range queries and point updates.",
        "advanced", "O(n) build · O(log n) query", "O(4n)", 30, 12,
        prerequisites=("binary_trees", "recursion"), tags=("segment-tree", "range-query"),
    ),
    _catalog(
        "tree_fenwick_trees", "trees", "Fenwick Trees (Tree Perspective)",
        "Implicit binary indexed tree using lowest-set-bit jumps for compact O(log n) prefix sums.",
        "advanced", "O(log n) query/update", "O(n)", 25, 13,
        prerequisites=("prefix_sums", "tree_representation"), tags=("fenwick", "bit"),
    ),
    _catalog(
        "lowest_common_ancestor", "trees", "Lowest Common Ancestor",
        "Find the deepest node that is an ancestor of two target nodes in a binary tree or BST.",
        "intermediate", "O(V) binary tree · O(h) BST", "O(h)", 25, 14,
        prerequisites=("postorder_traversal", "binary_search_trees"), tags=("lca", "ancestors"),
    ),
    _catalog(
        "tree_diameter", "trees", "Tree Diameter",
        "Compute the longest path between any two nodes in O(V) via bottom-up height combination.",
        "intermediate", "O(V)", "O(h)", 20, 15,
        prerequisites=("tree_height_depth", "postorder_traversal"), tags=("diameter",),
    ),

    # =========================================================================
    # I. Heaps
    # =========================================================================
    _guided(
        "min_heap", "heaps", "Min Heap",
        "Complete binary tree stored in an array where every parent is <= its children, yielding O(1) min peek.",
        "intermediate", "O(1) peek · O(log n) push/pop", "O(n)", 25, 1,
        prerequisites=("binary_trees", "tree_representation", "priority_queues"),
        objectives=(
            "Compute parent (i-1)//2 and child indices 2i+1, 2i+2.",
            "Trace sift-up on insert and sift-down on extract-min.",
        ),
        tags=("heap", "min-heap", "priority-queue"),
    ),
    _catalog(
        "max_heap", "heaps", "Max Heap",
        "Complete binary tree where every parent >= its children for O(1) max lookup and O(log n) extraction.",
        "intermediate", "O(1) peek · O(log n) push/pop", "O(n)", 20, 2,
        prerequisites=("min_heap",), tags=("heap", "max-heap"),
    ),
    _catalog(
        "heap_operations", "heaps", "Heap Operations",
        "Master insert (bubble-up), extract-top (swap with last + heapify-down), peek, and decrease-key.",
        "intermediate", "O(log n)", "O(1) aux", 20, 3,
        prerequisites=("min_heap",), tags=("sift-up", "sift-down"),
    ),
    _catalog(
        "heap_construction", "heaps", "Heap Construction",
        "Compare O(n log n) top-down repeated insertion with Floyd's O(n) bottom-up build-heap.",
        "intermediate", "O(n) bottom-up", "O(1) in-place", 20, 4,
        prerequisites=("heap_operations",), tags=("build-heap", "floyd"),
    ),
    _catalog(
        "heapify", "heaps", "Heapify",
        "Restore the heap invariant at node i in O(log n) when both left and right subtrees are already valid heaps.",
        "intermediate", "O(log n)", "O(1) iterative", 20, 5,
        prerequisites=("min_heap",), tags=("heapify",),
    ),
    _catalog(
        "heap_sort_algorithm", "heaps", "Heap Sort",
        "Sort an array in-place in O(n log n) worst-case time by building a max-heap and repeatedly extracting max.",
        "intermediate", "O(n log n)", "O(1)", 25, 6,
        prerequisites=("max_heap", "heapify"), tags=("heap-sort", "sorting"),
    ),
    _catalog(
        "top_k_problems", "heaps", "Top K Problems",
        "Maintain a size-k min-heap to find the k largest elements from n items in O(n log k) time.",
        "intermediate", "O(n log k)", "O(k)", 20, 7,
        prerequisites=("min_heap",), tags=("top-k", "streaming"),
    ),
    _catalog(
        "k_way_merge", "heaps", "K-way Merge",
        "Merge k sorted lists or streams in O(N log k) time using a min-heap holding the frontier element of each list.",
        "advanced", "O(N log k)", "O(k)", 25, 8,
        prerequisites=("min_heap", "merge_sort"), tags=("k-way-merge", "heap"),
    ),

    # =========================================================================
    # J. Graphs
    # =========================================================================
    _guided(
        "graph_fundamentals", "graphs", "Graph Fundamentals",
        "Vertices, edges, directed vs undirected, weighted vs unweighted, cycles, degrees, and connectivity.",
        "intermediate", "Conceptual", "Conceptual", 20, 1,
        prerequisites=("tree_fundamentals",),
        objectives=(
            "Distinguish directed vs undirected graphs, weighted vs unweighted edges, and simple cycles vs DAGs.",
            "Relate vertex in-degree/out-degree sums to total edge count |E|.",
        ),
        tags=("graphs", "terminology"),
        has_practice=False,
    ),
    _guided(
        "graph_representation", "graphs", "Graph Representation",
        "Choose between adjacency matrices, adjacency lists, and edge lists based on density and operations.",
        "intermediate", "Trade-offs", "O(V^2) vs O(V+E)", 20, 2,
        prerequisites=("graph_fundamentals",),
        objectives=(
            "Compare memory and query trade-offs of Adjacency Matrix, Adjacency List, and Edge List.",
            "Choose the right graph layout for sparse vs dense graph algorithms.",
        ),
        tags=("graphs", "representation"),
        has_practice=False,
    ),
    _guided(
        "adjacency_matrix", "graphs", "Adjacency Matrix",
        "Represent edges in a V x V matrix for O(1) edge existence checks at O(V^2) memory cost.",
        "intermediate", "O(1) edge check", "O(V^2)", 15, 3,
        prerequisites=("graph_representation", "multidimensional_arrays"),
        objectives=(
            "Construct a symmetric or directed V x V edge matrix from edge lists.",
            "Analyze O(1) edge lookup vs O(V) neighbor enumeration cost.",
        ),
        tags=("matrix", "dense-graph"),
    ),
    _guided(
        "adjacency_list", "graphs", "Adjacency List",
        "Store neighbor lists per vertex for O(V + E) space and optimal sparse graph traversal.",
        "intermediate", "O(deg(v)) neighbors", "O(V + E)", 15, 4,
        prerequisites=("graph_representation", "arrays"),
        objectives=(
            "Build O(V + E) neighbor lists for sparse graphs.",
            "Traverse outgoing edges in O(deg(v)) time without scanning empty slots.",
        ),
        tags=("adjacency-list", "sparse-graph"),
    ),
    _full(
        "graph_bfs", "graphs", "Breadth-First Search (BFS)",
        "Explore graphs level-by-level from a source using a FIFO queue and visited set to find shortest unweighted paths.",
        "intermediate", "O(V + E)", "O(V)", 30, 5,
        prerequisites=("graph_representation", "queues"),
        objectives=(
            "Trace FIFO queue state, visited marking on enqueue, and traversal order.",
            "Explain why marking visited at enqueue prevents duplicate visits.",
            "Use BFS to compute shortest hop distance in unweighted graphs.",
        ),
        tags=("graph", "bfs", "queue", "shortest-path"),
        is_featured=True, featured_rank=5,
    ),
    _full(
        "graph_dfs", "graphs", "Depth-First Search (DFS)",
        "Explore as far along each branch as possible before backtracking, using recursion or an explicit stack.",
        "intermediate", "O(V + E)", "O(V)", 25, 6,
        prerequisites=("graph_representation", "recursion", "stacks"),
        objectives=(
            "Trace DFS discovery order, visited set, and stack/call-stack backtracking.",
            "Contrast DFS exploration order with BFS level-by-level traversal.",
        ),
        tags=("graph", "dfs", "backtracking"),
    ),
    _full(
        "connected_components", "graphs", "Connected Components",
        "Count and label disconnected subgraphs in undirected graphs using repeated BFS/DFS or Union-Find.",
        "intermediate", "O(V + E)", "O(V)", 20, 7,
        prerequisites=("graph_bfs", "graph_dfs"),
        objectives=(
            "Sweep unvisited vertices to partition an undirected graph into connected components.",
            "Trace component labeling across BFS/DFS seeds.",
        ),
        tags=("components",),
    ),
    _full(
        "graph_cycle_detection", "graphs", "Cycle Detection in Graphs",
        "Detect cycles in undirected graphs (parent tracking) vs directed graphs (3-color recursion stack).",
        "intermediate", "O(V + E)", "O(V)", 25, 8,
        prerequisites=("graph_dfs",),
        objectives=(
            "Distinguish back edges (cycles) from cross/forward edges using 3-color DFS states.",
            "Explain why undirected parent tracking differs from directed recursion-stack tracking.",
        ),
        tags=("cycle-detection", "directed-graph"),
    ),
    _full(
        "topological_sorting", "graphs", "Topological Sorting",
        "Order vertices of a DAG linearly so every directed edge u -> v puts u before v (Kahn's BFS or DFS postorder).",
        "intermediate", "O(V + E)", "O(V)", 25, 9,
        prerequisites=("graph_bfs", "graph_dfs"),
        objectives=(
            "Compute in-degrees and trace Kahn's algorithm queue updates.",
            "Detect cycles when fewer than V vertices are output.",
        ),
        tags=("dag", "topological-sort", "kahns"),
    ),
    _guided(
        "shortest_path", "graphs", "Shortest Path Overview",
        "Select BFS (unweighted), Dijkstra (non-negative weights), Bellman-Ford (negative weights), or Floyd-Warshall (all-pairs).",
        "intermediate", "Algorithm dependent", "O(V) .. O(V^2)", 20, 10,
        prerequisites=("graph_bfs",),
        objectives=(
            "Select the optimal shortest-path algorithm based on edge weights, negative edges, and source count.",
            "Contrast edge relaxation strategies across BFS, Dijkstra, Bellman-Ford, and Floyd-Warshall.",
        ),
        tags=("shortest-path",),
        has_practice=False,
    ),
    _full(
        "dijkstras_algorithm", "graphs", "Dijkstra's Algorithm",
        "Greedily relax shortest distances from a source in graphs with non-negative edge weights using a min-heap.",
        "intermediate", "O((V + E) log V)", "O(V + E)", 30, 11,
        prerequisites=("graph_bfs", "min_heap"),
        objectives=(
            "Trace priority-queue extraction and edge relaxation d[u] + w < d[v].",
            "Explain why Dijkstra fails with negative edge weights.",
        ),
        tags=("dijkstra", "shortest-path", "greedy"),
    ),
    _full(
        "bellman_ford", "graphs", "Bellman-Ford",
        "Relax all E edges V - 1 times to handle negative weights and detect negative-weight cycles.",
        "advanced", "O(V * E)", "O(V)", 25, 12,
        prerequisites=("dijkstras_algorithm",),
        objectives=(
            "Trace V - 1 relaxation passes across directed edges with negative weights.",
            "Use the V-th verification pass to prove presence of reachable negative cycles.",
        ),
        tags=("bellman-ford", "negative-weights"),
    ),
    _full(
        "floyd_warshall", "graphs", "Floyd-Warshall",
        "Dynamic programming over intermediate vertices k to find all-pairs shortest paths in O(V^3).",
        "advanced", "O(V^3)", "O(V^2)", 25, 13,
        prerequisites=("shortest_path", "dp_2d"),
        objectives=(
            "Apply the DP state transition dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j]).",
            "Check negative diagonal entries dist[i][i] < 0 for negative cycles.",
        ),
        tags=("floyd-warshall", "all-pairs"),
    ),
    _guided(
        "minimum_spanning_trees", "graphs", "Minimum Spanning Trees",
        "Connect all vertices of a weighted undirected graph with V - 1 edges of minimum total weight.",
        "intermediate", "O(E log V)", "O(V + E)", 20, 14,
        prerequisites=("connected_components", "greedy_fundamentals"),
        objectives=(
            "Explain the Cut Property that proves both Prim's and Kruskal's greedy choices optimal.",
            "Compare Prim's vertex-centric heap approach vs Kruskal's edge-centric DSU approach.",
        ),
        tags=("mst",),
        has_practice=False,
    ),
    _full(
        "prims_algorithm", "graphs", "Prim's Algorithm",
        "Grow a minimum spanning tree from a starting vertex by always picking the cheapest frontier edge.",
        "advanced", "O((V + E) log V)", "O(V + E)", 25, 15,
        prerequisites=("minimum_spanning_trees", "min_heap"),
        objectives=(
            "Trace greedy min-heap frontier expansion from a start vertex.",
            "Skip edges whose target vertex is already inside the growing MST.",
        ),
        tags=("prim", "mst"),
    ),
    _full(
        "kruskals_algorithm", "graphs", "Kruskal's Algorithm",
        "Sort all edges by weight and greedily add non-cycle edges using Union-Find.",
        "advanced", "O(E log E)", "O(V)", 25, 16,
        prerequisites=("minimum_spanning_trees", "union_find"),
        objectives=(
            "Sort weighted edges globally and check endpoints with Disjoint Set Union.",
            "Reject cycle-forming edges until V - 1 MST edges connect all vertices.",
        ),
        tags=("kruskal", "mst"),
    ),
    _full(
        "graph_dsu", "graphs", "Disjoint Set Union (Graphs)",
        "Track connected components dynamically under edge additions in near-constant amortized time.",
        "intermediate", "O(alpha(n)) amortized", "O(n)", 20, 17,
        prerequisites=("connected_components",),
        objectives=(
            "Maintain dynamic graph connectivity across streaming edge unions and queries.",
            "Trace parent pointers and component counts under union/find.",
        ),
        tags=("dsu", "components"),
    ),
    _full(
        "union_find", "graphs", "Union Find",
        "Implement find with path compression and union by rank/size for O(alpha(n)) connectivity operations.",
        "intermediate", "O(alpha(n)) amortized", "O(n)", 25, 18,
        prerequisites=("graph_dsu",),
        objectives=(
            "Implement find(x) with path compression and union(a, b) by rank.",
            "Analyze why flat trees give O(alpha(n)) amortized query performance.",
        ),
        tags=("union-find", "path-compression"),
    ),

    # =========================================================================
    # K. Greedy Algorithms
    # =========================================================================
    _catalog(
        "greedy_fundamentals", "greedy", "Greedy Fundamentals",
        "Build global solutions via irrevocable locally optimal choices when greedy-choice property holds.",
        "intermediate", "Typically O(n log n)", "O(1) .. O(n)", 20, 1,
        prerequisites=("big_o_notation",), tags=("greedy",),
    ),
    _guided(
        "activity_selection", "greedy", "Activity Selection",
        "Sort intervals by earliest finish time and greedily select compatible activities to maximize count.",
        "intermediate", "O(n log n)", "O(1) .. O(n)", 25, 2,
        prerequisites=("greedy_fundamentals", "merge_sort"),
        objectives=(
            "Explain why sorting by earliest finish time (not start time or duration) is optimal.",
            "Trace compatible interval selection step by step.",
        ),
        tags=("greedy", "intervals"),
    ),
    _catalog(
        "interval_scheduling", "greedy", "Interval Scheduling",
        "Schedule non-overlapping intervals and compute minimum resources/rooms via sweep line or min-heap.",
        "intermediate", "O(n log n)", "O(n)", 25, 3,
        prerequisites=("activity_selection",), tags=("intervals", "scheduling"),
    ),
    _catalog(
        "fractional_knapsack", "greedy", "Fractional Knapsack",
        "Maximize total value when items can be split by sorting items by value-to-weight ratio.",
        "intermediate", "O(n log n)", "O(1)", 20, 4,
        prerequisites=("greedy_fundamentals",), tags=("knapsack", "greedy"),
    ),
    _catalog(
        "interval_merging", "greedy", "Interval Merging",
        "Sort intervals by start time and merge overlapping ranges in a single linear scan.",
        "beginner", "O(n log n)", "O(n)", 20, 5,
        prerequisites=("arrays",), tags=("intervals", "sorting"),
    ),
    _catalog(
        "huffman_coding", "greedy", "Huffman Coding",
        "Construct optimal prefix-free variable-length codes by repeatedly merging the two lowest-frequency nodes.",
        "advanced", "O(n log n)", "O(n)", 30, 6,
        prerequisites=("min_heap", "greedy_fundamentals"), tags=("huffman", "compression"),
    ),
    _catalog(
        "greedy_proof_techniques", "greedy", "Greedy Proof Techniques",
        "Prove greedy optimality via exchange arguments and 'greedy stays ahead' induction.",
        "advanced", "Proof Technique", "Conceptual", 25, 7,
        prerequisites=("activity_selection",), tags=("proof", "exchange-argument"),
    ),

    # =========================================================================
    # L. Backtracking
    # =========================================================================
    _catalog(
        "backtracking_fundamentals", "backtracking", "Backtracking Fundamentals",
        "Explore decision trees recursively using choose -> explore -> unchoose (state restoration) and pruning.",
        "intermediate", "Exponential", "O(depth)", 25, 1,
        prerequisites=("recursion",), tags=("backtracking", "recursion"),
    ),
    _guided(
        "permutations", "backtracking", "Permutations",
        "Generate all n! orderings of distinct or duplicate items using visited tracking or in-place swaps.",
        "intermediate", "O(n * n!)", "O(n)", 25, 2,
        prerequisites=("backtracking_fundamentals",),
        objectives=(
            "Trace the choose-explore-unchoose recursion tree for permutations.",
            "Distinguish permutations (order matters) from combinations (order does not matter).",
        ),
        tags=("backtracking", "permutations"),
    ),
    _catalog(
        "combinations", "backtracking", "Combinations",
        "Select k items out of n without order duplicates using a monotonically advancing start index.",
        "intermediate", "O(k * C(n,k))", "O(k)", 20, 3,
        prerequisites=("backtracking_fundamentals",), tags=("combinations",),
    ),
    _guided(
        "subsets", "backtracking", "Subsets (Power Set)",
        "Enumerate all 2^n subsets using include/exclude branching or iterative expansion.",
        "intermediate", "O(n * 2^n)", "O(n)", 25, 4,
        prerequisites=("backtracking_fundamentals",),
        objectives=(
            "Construct the binary include/exclude recursion tree.",
            "Handle duplicate elements by sorting and skipping adjacent equals at the same level.",
        ),
        tags=("subsets", "power-set", "backtracking"),
    ),
    _catalog(
        "n_queens", "backtracking", "N-Queens",
        "Place N queens row by row with O(1) column and diagonal conflict pruning.",
        "advanced", "O(N!)", "O(N)", 30, 5,
        prerequisites=("backtracking_fundamentals",), tags=("n-queens", "pruning"),
    ),
    _catalog(
        "sudoku_solver", "backtracking", "Sudoku Solver",
        "Solve 9x9 Sudoku boards via constraint checking on rows, columns, and 3x3 subgrids plus backtracking.",
        "advanced", "Exponential pruned", "O(1) board", 30, 6,
        prerequisites=("backtracking_fundamentals",), tags=("sudoku", "constraint-satisfaction"),
    ),
    _catalog(
        "combination_sum", "backtracking", "Combination Sum",
        "Find all unique combinations summing to target with candidate reuse or single-use pruning.",
        "intermediate", "O(2^t)", "O(t)", 25, 7,
        prerequisites=("combinations",), tags=("combination-sum", "pruning"),
    ),
    _catalog(
        "constraint_based_search", "backtracking", "Constraint-Based Search",
        "Reduce exponential search trees dramatically using forward checking, ordering heuristics, and branch pruning.",
        "advanced", "Problem dependent", "O(depth)", 25, 8,
        prerequisites=("n_queens", "sudoku_solver"), tags=("pruning", "csp"),
    ),

    # =========================================================================
    # M. Dynamic Programming
    # =========================================================================
    _catalog(
        "dp_fundamentals", "dynamic_programming", "DP Fundamentals",
        "Recognize overlapping subproblems and optimal substructure to transform exponential recursion into polynomial DP.",
        "intermediate", "Polynomial", "Polynomial", 25, 1,
        prerequisites=("recursion",), tags=("dp", "optimal-substructure"),
    ),
    _catalog(
        "memoization", "dynamic_programming", "Memoization",
        "Top-down recursion augmented with a cache so each distinct subproblem state executes once.",
        "intermediate", "States * Transition", "O(States)", 20, 2,
        prerequisites=("dp_fundamentals",), tags=("top-down", "memoization"),
    ),
    _catalog(
        "tabulation", "dynamic_programming", "Tabulation",
        "Bottom-up iterative table construction ordered from base cases to the target state.",
        "intermediate", "States * Transition", "O(States)", 20, 3,
        prerequisites=("dp_fundamentals",), tags=("bottom-up", "tabulation"),
    ),
    _catalog(
        "state_transitions", "dynamic_programming", "State Transitions",
        "Define DP state parameters cleanly, derive recurrence relations, and verify boundary base cases.",
        "intermediate", "Design Skill", "Design Skill", 25, 4,
        prerequisites=("memoization", "tabulation"), tags=("recurrence", "state"),
    ),
    _full(
        "dp_1d", "dynamic_programming", "1D Dynamic Programming",
        "Solve linear sequential DP problems (Climbing Stairs, House Robber) using 1D recurrence tables and O(1) space optimization.",
        "intermediate", "O(n)", "O(n) or O(1)", 25, 5,
        prerequisites=("dp_fundamentals", "tabulation"),
        objectives=(
            "Set base cases dp[0], dp[1] and trace dp[i] = dp[i-1] + dp[i-2].",
            "Explain how 1D DP removes exponential duplicate calls and can optimize to O(1) space.",
        ),
        tags=("dp", "1d-dp", "climbing-stairs"),
        is_featured=True, featured_rank=6,
    ),
    _full(
        "dp_2d", "dynamic_programming", "2D Dynamic Programming",
        "Fill two-dimensional DP tables for grids, pairs of prefixes, and interval subproblems.",
        "intermediate", "O(R * C)", "O(R * C)", 30, 6,
        prerequisites=("dp_1d", "multidimensional_arrays"),
        objectives=(
            "Initialize first row/column base cases in a 2D DP grid.",
            "Trace row-by-row transitions dp[r][c] = dp[r-1][c] + dp[r][c-1].",
        ),
        tags=("dp", "2d-dp", "grid"),
    ),
    _full(
        "knapsack", "dynamic_programming", "0/1 Knapsack",
        "Choose items with weights and values without exceeding capacity using 2D/1D DP take-or-skip transitions.",
        "intermediate", "O(n * W)", "O(n * W) or O(W)", 30, 7,
        prerequisites=("dp_2d",),
        objectives=(
            "Formulate dp[i][w] = max(dp[i-1][w], val[i] + dp[i-1][w - wt[i]]).",
            "Trace the DP table and contrast 0/1 Knapsack with Fractional Knapsack.",
        ),
        tags=("dp", "knapsack", "optimization"),
    ),
    _full(
        "coin_change", "dynamic_programming", "Coin Change",
        "Compute the minimum number of coins needed to form an amount via bottom-up unbounded DP.",
        "intermediate", "O(amount * coins)", "O(amount)", 25, 8,
        prerequisites=("dp_1d",),
        objectives=(
            "Initialize dp[0] = 0 and dp[1..amount] = inf.",
            "Trace transitions dp[x] = min(dp[x], 1 + dp[x - coin]).",
        ),
        tags=("dp", "coin-change", "unbounded"),
    ),
    _catalog(
        "longest_common_subsequence", "dynamic_programming", "Longest Common Subsequence",
        "Compare two strings via a 2D DP grid matching character equality vs skipping either prefix.",
        "intermediate", "O(m * n)", "O(m * n)", 30, 9,
        prerequisites=("dp_2d",), tags=("lcs", "strings", "2d-dp"),
    ),
    _catalog(
        "longest_increasing_subsequence", "dynamic_programming", "Longest Increasing Subsequence",
        "Solve LIS in O(n^2) DP or O(n log n) patience-sorting with binary search (lower_bound).",
        "intermediate", "O(n^2) or O(n log n)", "O(n)", 30, 10,
        prerequisites=("dp_1d", "lower_upper_bound"), tags=("lis", "dp", "binary-search"),
    ),
    _catalog(
        "matrix_chain_multiplication", "dynamic_programming", "Matrix Chain Multiplication",
        "Interval DP determining optimal parenthesization order to minimize scalar multiplications.",
        "advanced", "O(n^3)", "O(n^2)", 30, 11,
        prerequisites=("dp_2d",), tags=("interval-dp", "mcm"),
    ),
    _catalog(
        "grid_dp", "dynamic_programming", "Grid DP",
        "Solve shortest/min-cost/unique path problems across 2D grids with obstacles and directional transitions.",
        "intermediate", "O(R * C)", "O(R * C) or O(C)", 25, 12,
        prerequisites=("dp_2d",), tags=("grid-dp",),
    ),
    _catalog(
        "dp_on_trees", "dynamic_programming", "DP on Trees",
        "Combine postorder DFS with subtree state transitions for tree independent sets and path optimizations.",
        "advanced", "O(V)", "O(V)", 30, 13,
        prerequisites=("postorder_traversal", "dp_fundamentals"), tags=("tree-dp",),
    ),
    _catalog(
        "dp_on_subsequences", "dynamic_programming", "DP on Subsequences",
        "Apply include/exclude DP states to subset sum, partition equal subset sum, and target sum.",
        "intermediate", "O(n * S)", "O(S)", 25, 14,
        prerequisites=("knapsack",), tags=("subsequence-dp", "subset-sum"),
    ),

    # =========================================================================
    # N. Tries and Advanced Structures
    # =========================================================================
    _guided(
        "trie", "tries_advanced", "Trie (Prefix Tree)",
        "Store strings character-by-character in a rooted tree for O(L) prefix search, autocomplete, and word lookup.",
        "intermediate", "O(L) insert/search", "O(total chars)", 25, 1,
        prerequisites=("tree_fundamentals", "strings", "hash_maps"),
        objectives=(
            "Design TrieNode with child links and end-of-word flag.",
            "Contrast prefix lookup efficiency against sorting and hash maps.",
        ),
        tags=("trie", "prefix-tree", "strings"),
    ),
    _catalog(
        "compressed_trie", "tries_advanced", "Compressed Trie (Radix Tree)",
        "Collapse single-child chains into edge strings to save memory in routing tables and dictionaries.",
        "advanced", "O(L)", "O(compressed nodes)", 25, 2,
        prerequisites=("trie",), tags=("radix-tree", "compressed-trie"),
    ),
    _catalog(
        "segment_tree", "tries_advanced", "Segment Tree",
        "Answer range sum/min/max queries and point updates over dynamic arrays in O(log n) time.",
        "advanced", "O(n) build · O(log n) op", "O(4n)", 35, 3,
        prerequisites=("recursion", "binary_trees"), tags=("segment-tree", "range-query"),
    ),
    _catalog(
        "lazy_propagation", "tries_advanced", "Lazy Propagation",
        "Defer range updates inside Segment Trees using pending-update flags to achieve O(log n) range updates.",
        "advanced", "O(log n) range update", "O(4n)", 30, 4,
        prerequisites=("segment_tree",), tags=("segment-tree", "lazy-propagation"),
    ),
    _catalog(
        "fenwick_tree", "tries_advanced", "Fenwick Tree (Binary Indexed Tree)",
        "Compact array-based structure maintaining prefix aggregates in O(log n) time via i & -i bit manipulation.",
        "advanced", "O(log n)", "O(n)", 25, 5,
        prerequisites=("prefix_sums",), tags=("fenwick", "bit"),
    ),
    _catalog(
        "sparse_table", "tries_advanced", "Sparse Table",
        "Precompute power-of-two intervals for O(1) static idempotent range minimum/maximum queries.",
        "advanced", "O(n log n) build · O(1) RMQ", "O(n log n)", 25, 6,
        prerequisites=("dp_2d", "math_foundations_dsa"), tags=("sparse-table", "rmq"),
    ),
    _full(
        "disjoint_set_union", "tries_advanced", "Disjoint Set Union (DSU)",
        "Maintain dynamic disjoint sets with path compression and union by rank in O(alpha(n)) amortized time.",
        "intermediate", "O(alpha(n)) amortized", "O(n)", 25, 7,
        prerequisites=("arrays", "graph_fundamentals"),
        objectives=(
            "Implement find(x) with path compression and union(a, b) by rank/size.",
            "Apply DSU to dynamic connectivity and Kruskal's MST.",
        ),
        tags=("dsu", "union-find"),
    ),
    _catalog(
        "ordered_data_structures", "tries_advanced", "Ordered Data Structures",
        "Self-balancing ordered maps/sets (TreeMap, std::set, order-statistic trees) supporting predecessor/successor in O(log n).",
        "advanced", "O(log n)", "O(n)", 25, 8,
        prerequisites=("balanced_trees",), tags=("ordered-set", "treemap"),
    ),
    _catalog(
        "advanced_graph_structures", "tries_advanced", "Advanced Graph Structures",
        "Strongly connected components (Tarjan/Kosaraju), bridges, articulation points, and Eulerian/bipartite structures.",
        "advanced", "O(V + E)", "O(V + E)", 35, 9,
        prerequisites=("graph_dfs", "topological_sorting"), tags=("scc", "tarjan", "bridges"),
    ),
]


TOPIC_BY_ID: dict[str, TopicDef] = {t.topic_id: t for t in TOPICS}
CATEGORY_BY_ID: dict[str, CategoryDef] = {c.category_id: c for c in CATEGORIES}
