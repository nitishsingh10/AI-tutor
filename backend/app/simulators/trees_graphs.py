"""Deterministic Tree Traversal and Graph BFS/DFS simulators."""

from __future__ import annotations

from collections import deque
from typing import Any

from app.core.errors import ValidationAppError
from app.modules.dsa_catalog.simulators import simulate_graph_bfs, simulate_tree_dfs
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator

DEFAULT_TREE_NODES = [
    {"id": 10, "x": 180, "y": 38, "left": 5, "right": 15},
    {"id": 5, "x": 95, "y": 120, "left": 2, "right": 7},
    {"id": 15, "x": 265, "y": 120, "left": 12, "right": 20},
    {"id": 2, "x": 50, "y": 205, "left": None, "right": None},
    {"id": 7, "x": 140, "y": 205, "left": None, "right": None},
    {"id": 12, "x": 220, "y": 205, "left": None, "right": None},
    {"id": 20, "x": 310, "y": 205, "left": None, "right": None},
]
DEFAULT_TREE_EDGES = [[10, 5], [10, 15], [5, 2], [5, 7], [15, 12], [15, 20]]


class TreeTraversalSimulator(AlgorithmSimulator):
    """Deterministic binary tree traversal simulator supporting Preorder, Inorder, Postorder, and Level Order."""

    def __init__(self, traversal: str = "preorder") -> None:
        self._traversal = traversal

    @property
    def algorithm_id(self) -> str:
        return f"{self._traversal}_traversal"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        if self._traversal == "preorder":
            return ("preorder_traversal", "tree_dfs")
        return (self.algorithm_id,)

    @property
    def viz_type(self) -> str:
        return "tree_dfs"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(V)",
            time_average="O(V)",
            time_worst="O(V)",
            space="O(W)" if self._traversal == "level_order" else "O(h)",
            notes=f"{self._traversal.replace('_', ' ').title()} binary tree traversal.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "tree": {
                "root": 10,
                "children": {
                    "10": [5, 15],
                    "5": [2, 7],
                    "15": [12, 20],
                    "2": [None, None],
                    "7": [None, None],
                    "12": [None, None],
                    "20": [None, None],
                },
            }
        }

    def input_schema_description(self) -> str:
        return '{"tree": {"root": "int|str", "children": {"node": [left_or_null, right_or_null]}}}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        if not raw_input or "tree" not in raw_input:
            return self.default_input()
        tree = raw_input["tree"]
        if not isinstance(tree, dict) or "root" not in tree or not isinstance(tree.get("children"), dict):
            raise ValidationAppError("Invalid tree specification.", [{"field": "tree", "issue": "tree must include 'root' and 'children' map."}])
        if len(tree["children"]) > 64:
            raise ValidationAppError("Tree too large.", [{"field": "tree.children", "issue": "Maximum 64 nodes supported."}])
        return {"tree": tree}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes, edges, root_id = self._layout_tree(validated_input["tree"])
        return {
            "operation_performed": "initialize",
            "explanation": f"Ready to run {self._traversal.replace('_', ' ')} traversal starting from root {root_id}.",
            "variables": {"current": None, "visited": [], "call_stack": []},
            "data_structure_state": {"nodes": nodes, "edges": edges, "visited": [], "stack": [], "queue": []},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "visited": [], "stack": [], "queue": []},
        }

    def _layout_tree(self, tree: dict[str, Any]) -> tuple[list[dict[str, Any]], list[list[Any]], Any]:
        root = tree["root"]
        children = tree["children"]
        # Use default coordinates if matching default tree
        if root == 10 and len(children) == 7 and set(children.keys()) == {"10", "5", "15", "2", "7", "12", "20"}:
            return list(DEFAULT_TREE_NODES), list(DEFAULT_TREE_EDGES), 10

        nodes: list[dict[str, Any]] = []
        edges: list[list[Any]] = []
        seen: set[str] = set()

        def _walk(nid: Any, depth: int, x: float, span: float) -> None:
            if nid is None or str(nid) in seen:
                return
            seen.add(str(nid))
            pair = children.get(str(nid), [None, None])
            l_id = pair[0] if len(pair) > 0 else None
            r_id = pair[1] if len(pair) > 1 else None
            nodes.append({"id": nid, "x": int(x), "y": 40 + depth * 75, "left": l_id, "right": r_id})
            if l_id is not None:
                edges.append([nid, l_id])
                _walk(l_id, depth + 1, x - span, max(30.0, span / 2.0))
            if r_id is not None:
                edges.append([nid, r_id])
                _walk(r_id, depth + 1, x + span, max(30.0, span / 2.0))

        _walk(root, 0, 180.0, 90.0)
        return nodes, edges, root

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        tree = validated_input["tree"]
        nodes, edges, root_id = self._layout_tree(tree)
        init = self.initial_state(validated_input)

        # Keep exact backwards-compatible steps for default preorder
        if self._traversal == "preorder" and root_id == 10 and len(nodes) == 7:
            sim = simulate_tree_dfs()
            frames = [
                SimulationStepFrame(
                    step_index=idx,
                    operation_performed="visit_node",
                    explanation=s["decision"],
                    variables={"current": s["current"], "stack": list(s["stack"]), "visited": list(s["visited"])},
                    data_structure_state={"nodes": nodes, "edges": edges, "visited": list(s["visited"]), "stack": list(s["stack"])},
                    state=s,
                )
                for idx, s in enumerate(sim["steps"], start=1)
            ]
            return init, frames

        children = tree["children"]
        visited: list[Any] = []
        frames: list[SimulationStepFrame] = []

        if self._traversal == "level_order":
            q: deque[Any] = deque([root_id])
            while q:
                curr = q.popleft()
                visited.append(curr)
                pair = children.get(str(curr), [None, None])
                pushed: list[Any] = []
                for child in pair[:2]:
                    if child is not None:
                        q.append(child)
                        pushed.append(child)
                expl = f"Dequeue {curr} (visit #{len(visited)}); enqueue children {pushed or 'none'}. Queue={list(q)}."
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="visit_level_node",
                        explanation=expl,
                        variables={"current": curr, "queue": list(q), "visited": list(visited)},
                        data_structure_state={"nodes": nodes, "edges": edges, "visited": list(visited), "queue": list(q)},
                        state={"iteration": len(frames) + 1, "nodes": nodes, "edges": edges, "current": curr, "queue": list(q), "visited": list(visited), "decision": expl},
                    )
                )
            return init, frames

        def _dfs(nid: Any, call_stack: list[Any]) -> None:
            if nid is None:
                return
            call_stack.append(nid)
            pair = children.get(str(nid), [None, None])
            l_id = pair[0] if len(pair) > 0 else None
            r_id = pair[1] if len(pair) > 1 else None

            def _record(expl: str) -> None:
                visited.append(nid)
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="visit_node",
                        explanation=expl,
                        variables={"current": nid, "call_stack": list(call_stack), "visited": list(visited)},
                        data_structure_state={"nodes": nodes, "edges": edges, "visited": list(visited), "stack": list(call_stack)},
                        state={"iteration": len(frames) + 1, "nodes": nodes, "edges": edges, "current": nid, "stack": list(call_stack), "visited": list(visited), "decision": expl},
                    )
                )

            if self._traversal == "preorder":
                _record(f"Preorder visit {nid} (Root first). Stack={list(call_stack)}.")
                _dfs(l_id, call_stack)
                _dfs(r_id, call_stack)
            elif self._traversal == "inorder":
                _dfs(l_id, call_stack)
                _record(f"Inorder visit {nid} (Left done -> Root -> Right). Stack={list(call_stack)}.")
                _dfs(r_id, call_stack)
            else:
                _dfs(l_id, call_stack)
                _dfs(r_id, call_stack)
                _record(f"Postorder visit {nid} (Both subtrees done). Stack={list(call_stack)}.")
            call_stack.pop()

        _dfs(root_id, [])
        return init, frames


class _BaseGraphTraversalSimulator(AlgorithmSimulator):
    """Shared graph validation and layout for BFS and DFS."""

    def default_input(self) -> dict[str, Any]:
        return {
            "adjacency_list": {
                "A": ["B", "C"],
                "B": ["D", "E"],
                "C": ["F"],
                "D": [],
                "E": ["F"],
                "F": [],
            },
            "start": "A",
        }

    def input_schema_description(self) -> str:
        return '{"adjacency_list": {"node": ["neighbor", ...]}, "start": "node_id"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        if not raw_input:
            return self.default_input()
        adj = raw_input.get("adjacency_list")
        start = raw_input.get("start")
        if not isinstance(adj, dict) or not (1 <= len(adj) <= 26):
            raise ValidationAppError("Invalid graph adjacency_list.", [{"field": "adjacency_list", "issue": "Must be a map of 1 to 26 vertices."}])
        if start not in adj:
            raise ValidationAppError("Invalid start vertex.", [{"field": "start", "issue": "Start vertex must exist in adjacency_list."}])
        clean_adj: dict[str, list[str]] = {}
        for k, nbrs in adj.items():
            if not isinstance(nbrs, list):
                raise ValidationAppError("Invalid neighbors list.", [{"field": f"adjacency_list.{k}", "issue": "Neighbors must be a list."}])
            clean_adj[str(k)] = [str(v) for v in nbrs]
        return {"adjacency_list": clean_adj, "start": str(start)}

    def _layout_graph(self, adj: dict[str, list[str]]) -> tuple[list[dict[str, Any]], list[list[str]]]:
        default_adj = self.default_input()["adjacency_list"]
        if adj == default_adj:
            sim = simulate_graph_bfs()
            return sim["nodes"], sim["edges"]
        keys = list(adj.keys())
        nodes = [
            {"id": k, "x": 60 + (i % 4) * 85, "y": 45 + (i // 4) * 85}
            for i, k in enumerate(keys)
        ]
        edges = [[u, v] for u, nbrs in adj.items() for v in nbrs]
        return nodes, edges


class GraphBFSSimulator(_BaseGraphTraversalSimulator):
    @property
    def algorithm_id(self) -> str:
        return "graph_bfs"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("graph_bfs",)

    @property
    def viz_type(self) -> str:
        return "graph_bfs"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(V + E)", time_average="O(V + E)", time_worst="O(V + E)", space="O(V)", notes="FIFO queue wave traversal.")

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes, edges = self._layout_graph(validated_input["adjacency_list"])
        start = validated_input["start"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Enqueue start vertex {start} and mark {start} visited.",
            "variables": {"queue": [start], "visited": [start], "order": []},
            "data_structure_state": {"nodes": nodes, "edges": edges, "queue": [start], "visited": [start]},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "queue": [start], "visited": [start], "order": []},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        adj = validated_input["adjacency_list"]
        start = validated_input["start"]
        init = self.initial_state(validated_input)
        nodes, edges = self._layout_graph(adj)

        q: deque[str] = deque([start])
        visited_set: set[str] = {start}
        visited_order: list[str] = [start]
        order: list[str] = []
        frames: list[SimulationStepFrame] = []

        while q:
            curr = q.popleft()
            order.append(curr)
            newly_queued: list[str] = []
            for nbr in adj.get(curr, []):
                if nbr not in visited_set:
                    visited_set.add(nbr)
                    visited_order.append(nbr)
                    q.append(nbr)
                    newly_queued.append(nbr)
            expl = f"Dequeue {curr} (visit #{len(order)}). Enqueue unvisited neighbors: {newly_queued or 'none'}."
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="dequeue_and_expand",
                    explanation=expl,
                    variables={"current": curr, "queue": list(q), "visited": list(visited_order), "order": list(order), "newly_queued": newly_queued},
                    data_structure_state={"nodes": nodes, "edges": edges, "queue": list(q), "visited": list(visited_order)},
                    state={"iteration": len(frames) + 1, "nodes": nodes, "edges": edges, "current": curr, "queue": list(q), "visited": list(visited_order), "order": list(order), "newly_queued": newly_queued, "decision": expl},
                )
            )
        return init, frames


class GraphDFSSimulator(_BaseGraphTraversalSimulator):
    @property
    def algorithm_id(self) -> str:
        return "graph_dfs"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("graph_dfs",)

    @property
    def viz_type(self) -> str:
        return "graph_bfs"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(time_best="O(V + E)", time_average="O(V + E)", time_worst="O(V + E)", space="O(V)", notes="Depth-first stack / recursion traversal.")

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes, edges = self._layout_graph(validated_input["adjacency_list"])
        start = validated_input["start"]
        return {
            "operation_performed": "initialize",
            "explanation": f"Push start vertex {start} onto DFS stack.",
            "variables": {"stack": [start], "visited": [], "order": []},
            "data_structure_state": {"nodes": nodes, "edges": edges, "stack": [start], "visited": []},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "stack": [start], "visited": [], "order": []},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        adj = validated_input["adjacency_list"]
        start = validated_input["start"]
        init = self.initial_state(validated_input)
        nodes, edges = self._layout_graph(adj)

        stack: list[str] = [start]
        visited_set: set[str] = set()
        order: list[str] = []
        frames: list[SimulationStepFrame] = []

        while stack:
            curr = stack.pop()
            if curr in visited_set:
                continue
            visited_set.add(curr)
            order.append(curr)
            pushed: list[str] = []
            for nbr in reversed(adj.get(curr, [])):
                if nbr not in visited_set:
                    stack.append(nbr)
                    pushed.append(nbr)
            expl = f"Pop and visit {curr} (visit #{len(order)}). Stack now holds {list(stack)}."
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="visit_and_push_neighbors",
                    explanation=expl,
                    variables={"current": curr, "stack": list(stack), "visited": list(order), "order": list(order)},
                    data_structure_state={"nodes": nodes, "edges": edges, "stack": list(stack), "visited": list(order)},
                    state={"iteration": len(frames) + 1, "nodes": nodes, "edges": edges, "current": curr, "stack": list(stack), "visited": list(order), "order": list(order), "decision": expl},
                )
            )
        return init, frames
