# Deterministic Simulator & Visualization Trace Protocol

The simulator engine produces deterministic, step-by-step execution traces completely independent of any LLM. **Topics without a deterministic simulator (`capabilities.simulator === false`) return `422 SIMULATOR_NOT_SUPPORTED` and never fake execution.**

## 1. Supported Algorithms (`algorithm_id` / `topic_id`)

36 deterministic simulators are implemented across all requested algorithm families:
- **Searching:** `binary_search` *(reference)*, `linear_search`, `lower_upper_bound`
- **Arrays & Windows:** `two_pointers`, `sliding_window`
- **Sorting:** `bubble_sort`, `selection_sort`, `insertion_sort`, `merge_sort`, `quick_sort`
- **Stacks & Queues:** `stacks`, `queues`, `expression_evaluation`
- **Linked Lists:** `singly_linked_lists`, `linked_list_insertion_deletion`, `linked_list_reversal`
- **Trees:** `preorder_traversal` (also mapped to `tree_dfs`), `inorder_traversal`, `postorder_traversal`, `level_order_traversal`
- **Graphs & DSU:** `graph_bfs`, `graph_dfs`, `connected_components`, `graph_cycle_detection`, `topological_sorting`, `dijkstras_algorithm`, `bellman_ford`, `floyd_warshall`, `prims_algorithm`, `kruskals_algorithm`, `union_find` (mapped to `union_find`, `graph_dsu`, `disjoint_set_union`)
- **Recursion & DP:** `recursion`, `dp_1d` (`dp_climbing_stairs`), `coin_change`, `knapsack`, `dp_2d`

## 2. Common Trace Schema (`SimulationTraceResponse`)

Every simulation endpoint (`POST /simulations`, `GET /simulations/{id}`, `POST /simulations/{id}/step`, `POST /simulations/{id}/reset`) returns:

```json
{
  "simulation_id": "sim_515291d5c557",
  "algorithm_id": "binary_search",
  "topic_id": "binary_search",
  "viz_type": "binary_search",
  "input": { "array": [3, 8, 12, 17, 23, 31, 38, 42, 56], "target": 31 },
  "current_step": 1,
  "total_steps": 3,
  "current_state": { "...": "step payload for active viz_type" },
  "operation_performed": "narrow_right",
  "variables": { "low": 0, "high": 8, "mid": 4, "mid_value": 23, "next_low": 5, "next_high": 8, "target": 31, "inspected_count": 1, "found": false },
  "data_structure_state": { "array": [3, 8, 12, 17, 23, 31, 38, 42, 56], "element_states": ["active", "active", "active", "active", "mid", "active", "active", "active", "active"] },
  "explanation": "Iteration 1: low=0, high=8, mid=4 (array[4]=23). array[4] (23) < 31 -> 31 is greater. Set low = 5",
  "completion_status": "in_progress",
  "is_completed": false,
  "complexity_metadata": {
    "time_best": "O(1)",
    "time_average": "O(log n)",
    "time_worst": "O(log n)",
    "space": "O(1)",
    "notes": "Requires sorted ascending input with O(1) random access."
  },
  "steps": [ "..." ],
  "is_deterministic": true
}
```

## 3. Visualization Types (`viz_type`)

| `viz_type` | `data_structure_state` Shape | Used By |
|---|---|---|
| `binary_search` | `{ array: int[], element_states: ("active" \| "mid" \| "found" \| "discarded")[] }` | `binary_search`, `lower_upper_bound` |
| `array_pointers` | `{ array: int[], element_states: ("active" \| "pointer" \| "window" \| "found" \| "discarded")[] }` | `linear_search`, `two_pointers`, `sliding_window` |
| `sorting` | `{ values: int[], comparing: int[] }` | `bubble_sort`, `selection_sort`, `insertion_sort`, `merge_sort`, `quick_sort` |
| `stack` | `{ stack: (int \| string)[], expression?: string }` | `stacks`, `expression_evaluation` |
| `queue` | `{ queue: (int \| string)[] }` | `queues` |
| `linked_list` | `{ nodes: int[], next_ptrs: int[] }` | `singly_linked_lists`, `linked_list_insertion_deletion`, `linked_list_reversal` |
| `tree_dfs` | `{ nodes: TreeNode[], edges: [id, id][], visited: id[], stack?: id[], queue?: id[] }` | `preorder_traversal`, `inorder_traversal`, `postorder_traversal`, `level_order_traversal` |
| `graph_bfs` | `{ nodes: GraphNode[], edges: [id, id][], visited: id[], queue?: id[], stack?: id[], edge_weights?: Record<string, number>, distances?: Record<string, number \| null>, mst_edges?: [id, id, number][], table?: (number \| null)[][] }` | `graph_bfs`, `graph_dfs`, `connected_components`, `graph_cycle_detection`, `topological_sorting`, `dijkstras_algorithm`, `bellman_ford`, `floyd_warshall`, `prims_algorithm`, `kruskals_algorithm`, `union_find` |
| `call_stack` | `{ call_stack: string[] }` | `recursion` |
| `dp_table` | `{ dp: (number \| null)[], active_index: number \| null, dependencies: number[] }` | `dp_1d`, `coin_change` |
| `dp_2d_table` | `{ table: number[][], active_cell: [number, number] }` | `knapsack`, `dp_2d` |

## 4. Lifecycle Commands

1. **Inspect capability & sample trace:** `GET /api/v1/topics/{topic_id}/visualization`
2. **Start simulation:** `POST /api/v1/simulations` (omit `input_data` for default input, or pass validated custom input)
3. **Step forward / backward / jump:** `POST /api/v1/simulations/{simulation_id}/step` with `{ "direction": "forward" | "backward" | "goto", "step_index": number }`
4. **Reset to step 0:** `POST /api/v1/simulations/{simulation_id}/reset`
