"""Deterministic Graph Algorithm simulators covering traversals, components, DAGs, shortest paths, MSTs, and DSU."""

from __future__ import annotations

import heapq
import math
from collections import deque
from typing import Any

from app.core.errors import ValidationAppError
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame
from app.simulators.base import AlgorithmSimulator

_PRESET_5_COORDS: dict[str, tuple[int, int]] = {
    "A": (70, 65),
    "B": (180, 42),
    "C": (290, 65),
    "D": (115, 195),
    "E": (250, 195),
}

_PRESET_4_COORDS: dict[str, tuple[int, int]] = {
    "A": (90, 55),
    "B": (270, 55),
    "C": (270, 190),
    "D": (90, 190),
}

_PRESET_6_COORDS: dict[str, tuple[int, int]] = {
    "A": (65, 55),
    "B": (65, 190),
    "C": (180, 55),
    "D": (180, 190),
    "E": (295, 122),
    "F": (295, 200),
}


def _layout_vertices(vertices: list[str]) -> list[dict[str, Any]]:
    """Compute balanced coordinates fitting inside the 360x245 SVG viewport."""
    n = len(vertices)
    if n == 4 and set(vertices) == set(_PRESET_4_COORDS):
        return [{"id": v, "x": _PRESET_4_COORDS[v][0], "y": _PRESET_4_COORDS[v][1]} for v in vertices]
    if n == 5 and set(vertices) == set(_PRESET_5_COORDS):
        return [{"id": v, "x": _PRESET_5_COORDS[v][0], "y": _PRESET_5_COORDS[v][1]} for v in vertices]
    if n == 6 and set(vertices) == set(_PRESET_6_COORDS):
        return [{"id": v, "x": _PRESET_6_COORDS[v][0], "y": _PRESET_6_COORDS[v][1]} for v in vertices]

    cx, cy, rx, ry = 180.0, 122.0, 122.0, 82.0
    out: list[dict[str, Any]] = []
    for idx, v in enumerate(vertices):
        if n == 1:
            out.append({"id": v, "x": int(cx), "y": int(cy)})
        else:
            angle = -math.pi / 2 + (2 * math.pi * idx) / n
            out.append({"id": v, "x": round(cx + rx * math.cos(angle)), "y": round(cy + ry * math.sin(angle))})
    return out


class _AdjacencyGraphBaseSimulator(AlgorithmSimulator):
    """Shared validator and SVG coordinate helper for unweighted graph simulators."""

    @property
    def viz_type(self) -> str:
        return "graph_bfs"

    def input_schema_description(self) -> str:
        return '{"adjacency_list": {"vertex": ["neighbor", ...]}}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        if not raw_input:
            return self.default_input()
        adj = raw_input.get("adjacency_list")
        if not isinstance(adj, dict) or not (1 <= len(adj) <= 26):
            raise ValidationAppError(
                "Invalid graph adjacency_list.",
                [{"field": "adjacency_list", "issue": "Provide a mapping of 1 to 26 vertices."}],
            )
        clean: dict[str, list[str]] = {}
        known = {str(k) for k in adj}
        for k, nbrs in adj.items():
            if not isinstance(nbrs, list):
                raise ValidationAppError(
                    "Invalid neighbors list.",
                    [{"field": f"adjacency_list.{k}", "issue": "Neighbors must be a list of vertex IDs."}],
                )
            clean[str(k)] = [str(v) for v in nbrs]
            for v in clean[str(k)]:
                if v not in known:
                    clean.setdefault(v, [])
        return {"adjacency_list": clean}

    def _graph_payload(self, adj: dict[str, list[str]]) -> tuple[list[dict[str, Any]], list[list[str]]]:
        keys = list(adj.keys())
        nodes = _layout_vertices(keys)
        edges = [[u, v] for u, nbrs in adj.items() for v in nbrs]
        return nodes, edges


class _WeightedGraphBaseSimulator(AlgorithmSimulator):
    """Shared validator and trace builder for weighted directed/undirected graph algorithms."""

    _allow_negative_weights: bool = True
    _default_directed: bool = True

    @property
    def viz_type(self) -> str:
        return "graph_bfs"

    def input_schema_description(self) -> str:
        return '{"nodes": ["A", "B", ...], "edges": [["A", "B", 4], ...], "start": "A"}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        if not raw_input:
            return self.default_input()

        raw_nodes = raw_input.get("nodes")
        raw_edges = raw_input.get("edges")
        if not isinstance(raw_nodes, list) or not (1 <= len(raw_nodes) <= 26):
            raise ValidationAppError(
                "Invalid weighted graph nodes.",
                [{"field": "nodes", "issue": "Provide 1 to 26 vertex identifiers."}],
            )
        if not isinstance(raw_edges, list) or len(raw_edges) > 200:
            raise ValidationAppError(
                "Invalid weighted graph edges.",
                [{"field": "edges", "issue": "Provide a list of up to 200 [u, v, weight] triples."}],
            )

        nodes = [str(n) for n in raw_nodes]
        node_set = set(nodes)
        edges: list[list[Any]] = []
        for idx, edge in enumerate(raw_edges):
            if not isinstance(edge, (list, tuple)) or len(edge) != 3:
                raise ValidationAppError(
                    "Invalid weighted edge format.",
                    [{"field": f"edges[{idx}]", "issue": "Each edge must be [u, v, weight]."}],
                )
            u, v, w = str(edge[0]), str(edge[1]), edge[2]
            if u not in node_set or v not in node_set:
                raise ValidationAppError(
                    "Edge references unknown vertex.",
                    [{"field": f"edges[{idx}]", "issue": f"Both '{u}' and '{v}' must exist in nodes."}],
                )
            if not isinstance(w, (int, float)) or isinstance(w, bool):
                raise ValidationAppError(
                    "Invalid edge weight.",
                    [{"field": f"edges[{idx}][2]", "issue": "Weight must be numeric."}],
                )
            if not self._allow_negative_weights and w < 0:
                raise ValidationAppError(
                    f"{self.algorithm_id.replace('_', ' ').title()} requires non-negative edge weights.",
                    [{"field": f"edges[{idx}][2]", "issue": f"Negative weight {w} is not supported; use Bellman-Ford for negative edges."}],
                )
            edges.append([u, v, int(w) if float(w).is_integer() else float(w)])

        start = str(raw_input.get("start", nodes[0]))
        if start not in node_set:
            raise ValidationAppError(
                "Invalid start vertex.",
                [{"field": "start", "issue": "Start vertex must exist in nodes."}],
            )
        return {"nodes": nodes, "edges": edges, "start": start}

    def _weighted_payload(
        self,
        nodes: list[str],
        edges: list[list[Any]],
    ) -> tuple[list[dict[str, Any]], list[list[str]], dict[str, Any]]:
        node_coords = _layout_vertices(nodes)
        edge_pairs = [[u, v] for u, v, _ in edges]
        edge_weights = {f"{u}->{v}": w for u, v, w in edges}
        return node_coords, edge_pairs, edge_weights


class ConnectedComponentsSimulator(_AdjacencyGraphBaseSimulator):
    """Counts and labels connected components via deterministic BFS sweeps."""

    @property
    def algorithm_id(self) -> str:
        return "connected_components"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("connected_components",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(V + E)",
            time_average="O(V + E)",
            time_worst="O(V + E)",
            space="O(V)",
            notes="Scans each vertex and edge at most once across disconnected components.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "adjacency_list": {
                "A": ["B"],
                "B": ["A", "D"],
                "C": ["E"],
                "D": ["B"],
                "E": ["C"],
            }
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes, edges = self._graph_payload(validated_input["adjacency_list"])
        return {
            "operation_performed": "initialize",
            "explanation": "Ready to sweep vertices and discover all connected components.",
            "variables": {"component_count": 0, "components": {}, "visited": [], "queue": []},
            "data_structure_state": {"nodes": nodes, "edges": edges, "visited": [], "queue": []},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "visited": [], "queue": [], "components": {}},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        adj = validated_input["adjacency_list"]
        init = self.initial_state(validated_input)
        nodes, edges = self._graph_payload(adj)

        visited_set: set[str] = set()
        visited_order: list[str] = []
        components: dict[str, int] = {}
        comp_id = 0
        frames: list[SimulationStepFrame] = []

        for seed in adj:
            if seed in visited_set:
                continue
            comp_id += 1
            q: deque[str] = deque([seed])
            visited_set.add(seed)
            visited_order.append(seed)
            components[seed] = comp_id
            comp_members: list[str] = []

            while q:
                curr = q.popleft()
                comp_members.append(curr)
                for nbr in adj.get(curr, []):
                    if nbr not in visited_set:
                        visited_set.add(nbr)
                        visited_order.append(nbr)
                        components[nbr] = comp_id
                        q.append(nbr)
                expl = (
                    f"Component #{comp_id}: visit {curr}; discovered members so far {comp_members}. "
                    f"Queue={list(q)}."
                )
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="expand_component",
                        explanation=expl,
                        variables={
                            "current": curr,
                            "component_id": comp_id,
                            "component_count": comp_id,
                            "components": dict(components),
                            "queue": list(q),
                            "visited": list(visited_order),
                        },
                        data_structure_state={
                            "nodes": nodes,
                            "edges": edges,
                            "visited": list(visited_order),
                            "queue": list(q),
                            "components": dict(components),
                        },
                        state={
                            "iteration": len(frames) + 1,
                            "nodes": nodes,
                            "edges": edges,
                            "current": curr,
                            "visited": list(visited_order),
                            "queue": list(q),
                            "components": dict(components),
                            "component_count": comp_id,
                        },
                    )
                )
        return init, frames


class GraphCycleDetectionSimulator(_AdjacencyGraphBaseSimulator):
    """Detects directed cycles via 3-color DFS (0=unvisited, 1=visiting/on_stack, 2=done)."""

    @property
    def algorithm_id(self) -> str:
        return "graph_cycle_detection"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("graph_cycle_detection",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(V + E)",
            time_average="O(V + E)",
            time_worst="O(V + E)",
            space="O(V)",
            notes="Uses 3-color recursion state so cross edges in DAGs are not mistaken for cycles.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "adjacency_list": {
                "A": ["B", "C"],
                "B": ["D"],
                "C": ["E"],
                "D": ["C"],
                "E": ["B"],
            }
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes, edges = self._graph_payload(validated_input["adjacency_list"])
        color = {v: "unvisited" for v in validated_input["adjacency_list"]}
        return {
            "operation_performed": "initialize",
            "explanation": "Initialize all vertices as unvisited; track active recursion path to catch back edges.",
            "variables": {"color": color, "active_path": [], "cycle_detected": False, "cycle_edge": None},
            "data_structure_state": {"nodes": nodes, "edges": edges, "visited": [], "stack": []},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "visited": [], "stack": [], "cycle_detected": False},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        adj = validated_input["adjacency_list"]
        init = self.initial_state(validated_input)
        nodes, edges = self._graph_payload(adj)

        state_map = {v: 0 for v in adj}  # 0=unvisited, 1=visiting, 2=done
        path_stack: list[str] = []
        done_order: list[str] = []
        frames: list[SimulationStepFrame] = []
        found_cycle: dict[str, Any] = {"detected": False, "edge": None}

        def _color_labels() -> dict[str, str]:
            names = {0: "unvisited", 1: "visiting", 2: "done"}
            return {k: names[val] for k, val in state_map.items()}

        def _record(op: str, curr: str, expl: str) -> None:
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed=op,
                    explanation=expl,
                    variables={
                        "current": curr,
                        "active_path": list(path_stack),
                        "color": _color_labels(),
                        "cycle_detected": found_cycle["detected"],
                        "cycle_edge": found_cycle["edge"],
                    },
                    data_structure_state={
                        "nodes": nodes,
                        "edges": edges,
                        "visited": list(done_order),
                        "stack": list(path_stack),
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": nodes,
                        "edges": edges,
                        "current": curr,
                        "visited": list(done_order),
                        "stack": list(path_stack),
                        "cycle_detected": found_cycle["detected"],
                        "cycle_edge": found_cycle["edge"],
                    },
                )
            )

        def _dfs(u: str) -> bool:
            state_map[u] = 1
            path_stack.append(u)
            _record("enter_vertex", u, f"Enter {u} (mark visiting). Active recursion path={list(path_stack)}.")

            for v in adj.get(u, []):
                if state_map[v] == 1:
                    found_cycle["detected"] = True
                    found_cycle["edge"] = [u, v]
                    _record(
                        "cycle_detected",
                        v,
                        f"Back edge {u} -> {v} hits vertex already on active path! Directed cycle confirmed.",
                    )
                    return True
                if state_map[v] == 0 and _dfs(v):
                    return True

            path_stack.pop()
            state_map[u] = 2
            done_order.append(u)
            _record("finish_vertex", u, f"Finish {u} with no cycle through its descendants (mark done).")
            return False

        for vertex in adj:
            if state_map[vertex] == 0 and _dfs(vertex):
                break
        return init, frames


class TopologicalSortSimulator(_AdjacencyGraphBaseSimulator):
    """Deterministic Kahn's BFS topological sort simulator with in-degree tracking and cycle detection."""

    @property
    def algorithm_id(self) -> str:
        return "topological_sorting"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("topological_sorting",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(V + E)",
            time_average="O(V + E)",
            time_worst="O(V + E)",
            space="O(V)",
            notes="Kahn's BFS processes vertices whose remaining prerequisites reach in-degree 0.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "adjacency_list": {
                "A": ["C", "D"],
                "B": ["D"],
                "C": ["E"],
                "D": ["E", "F"],
                "E": ["F"],
                "F": [],
            }
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        adj = validated_input["adjacency_list"]
        nodes, edges = self._graph_payload(adj)
        indegree = {u: 0 for u in adj}
        for nbrs in adj.values():
            for v in nbrs:
                indegree[v] = indegree.get(v, 0) + 1
        zero_q = [u for u in adj if indegree[u] == 0]
        return {
            "operation_performed": "compute_indegrees",
            "explanation": f"Computed initial in-degrees; enqueue zero-prerequisite vertices {zero_q}.",
            "variables": {"in_degrees": indegree, "queue": zero_q, "order": []},
            "data_structure_state": {"nodes": nodes, "edges": edges, "queue": zero_q, "visited": []},
            "state": {"iteration": 0, "nodes": nodes, "edges": edges, "current": None, "queue": zero_q, "visited": [], "in_degrees": indegree},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        adj = validated_input["adjacency_list"]
        init = self.initial_state(validated_input)
        nodes, edges = self._graph_payload(adj)

        indegree = {u: 0 for u in adj}
        for nbrs in adj.values():
            for v in nbrs:
                indegree[v] = indegree.get(v, 0) + 1

        q: deque[str] = deque([u for u in adj if indegree[u] == 0])
        order: list[str] = []
        frames: list[SimulationStepFrame] = []

        while q:
            u = q.popleft()
            order.append(u)
            unlocked: list[str] = []
            for v in adj.get(u, []):
                indegree[v] -= 1
                if indegree[v] == 0:
                    q.append(v)
                    unlocked.append(v)
            expl = (
                f"Pop {u} (rank #{len(order)} in topological order). Decrement neighbors -> unlocked zero-indegree: {unlocked or 'none'}."
            )
            if not q and len(order) < len(adj):
                expl += " Queue emptied early: remaining vertices form a directed cycle (not a DAG)!"
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="emit_and_relax_indegrees",
                    explanation=expl,
                    variables={
                        "current": u,
                        "in_degrees": dict(indegree),
                        "queue": list(q),
                        "order": list(order),
                        "unlocked": unlocked,
                        "is_valid_dag": len(order) == len(adj),
                    },
                    data_structure_state={
                        "nodes": nodes,
                        "edges": edges,
                        "queue": list(q),
                        "visited": list(order),
                        "in_degrees": dict(indegree),
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": nodes,
                        "edges": edges,
                        "current": u,
                        "queue": list(q),
                        "visited": list(order),
                        "order": list(order),
                        "in_degrees": dict(indegree),
                    },
                )
            )

        if not frames:
            frames.append(
                SimulationStepFrame(
                    step_index=1,
                    operation_performed="cycle_blocked",
                    explanation="No vertex has in-degree 0; graph contains a cycle and has no valid topological order.",
                    variables={"in_degrees": dict(indegree), "queue": [], "order": [], "is_valid_dag": False},
                    data_structure_state={"nodes": nodes, "edges": edges, "queue": [], "visited": []},
                    state={"iteration": 1, "nodes": nodes, "edges": edges, "current": None, "queue": [], "visited": [], "is_valid_dag": False},
                )
            )
        return init, frames


class DijkstrasSimulator(_WeightedGraphBaseSimulator):
    """Deterministic Dijkstra shortest path simulator with min-heap and relaxation trace."""

    _allow_negative_weights = False

    @property
    def algorithm_id(self) -> str:
        return "dijkstras_algorithm"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("dijkstras_algorithm",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O((V + E) log V)",
            time_average="O((V + E) log V)",
            time_worst="O((V + E) log V)",
            space="O(V + E)",
            notes="Binary min-heap greedy relaxation; requires all edge weights >= 0.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "nodes": ["A", "B", "C", "D", "E"],
            "edges": [
                ["A", "B", 4],
                ["A", "C", 2],
                ["C", "B", 1],
                ["B", "D", 5],
                ["C", "D", 8],
                ["C", "E", 10],
                ["D", "E", 2],
            ],
            "start": "A",
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)
        dist = {n: (0 if n == start else None) for n in nodes}
        return {
            "operation_performed": "initialize",
            "explanation": f"Set dist[{start}] = 0 and all other distances = INF; push (0, {start}) onto min-heap.",
            "variables": {"distances": dist, "settled": [], "heap": [[0, start]], "parent": {}},
            "data_structure_state": {"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": [], "queue": [start], "distances": dist},
            "state": {"iteration": 0, "nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "current": start, "visited": [], "queue": [start], "distances": dist},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        init = self.initial_state(validated_input)
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)

        adj: dict[str, list[tuple[str, float | int]]] = {n: [] for n in nodes}
        for u, v, w in edges:
            adj[u].append((v, w))

        dist: dict[str, float] = {n: math.inf for n in nodes}
        dist[start] = 0
        parent: dict[str, str | None] = {n: None for n in nodes}
        pq: list[tuple[float, str]] = [(0, start)]
        settled: list[str] = []
        settled_set: set[str] = set()
        frames: list[SimulationStepFrame] = []

        def _fmt_dist() -> dict[str, Any]:
            return {k: (None if math.isinf(val) else val) for k, val in dist.items()}

        while pq:
            d, u = heapq.heappop(pq)
            if u in settled_set or d > dist[u]:
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="skip_stale_entry",
                        explanation=f"Pop stale heap entry ({d}, {u}) since shorter distance dist[{u}]={dist[u]} is already settled.",
                        variables={"current": u, "distances": _fmt_dist(), "settled": list(settled), "heap": [[x, y] for x, y in sorted(pq)]},
                        data_structure_state={"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": list(settled), "queue": [y for _, y in sorted(pq)], "distances": _fmt_dist()},
                        state={"iteration": len(frames) + 1, "nodes": coords, "edges": edge_pairs, "current": u, "visited": list(settled), "queue": [y for _, y in sorted(pq)], "distances": _fmt_dist()},
                    )
                )
                continue

            settled_set.add(u)
            settled.append(u)
            relaxed: list[str] = []
            for v, w in adj[u]:
                cand = d + w
                if cand < dist[v]:
                    dist[v] = cand
                    parent[v] = u
                    heapq.heappush(pq, (cand, v))
                    relaxed.append(f"{v}={cand}")

            expl = f"Settle {u} at distance {d}; relax outgoing edges -> updates: {relaxed or 'none'}."
            frontier = [y for _, y in sorted(pq) if y not in settled_set]
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="settle_and_relax",
                    explanation=expl,
                    variables={
                        "current": u,
                        "settled": list(settled),
                        "distances": _fmt_dist(),
                        "parent": {k: val for k, val in parent.items() if val is not None},
                        "heap": [[x, y] for x, y in sorted(pq)],
                    },
                    data_structure_state={
                        "nodes": coords,
                        "edges": edge_pairs,
                        "edge_weights": edge_weights,
                        "visited": list(settled),
                        "queue": frontier,
                        "distances": _fmt_dist(),
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": coords,
                        "edges": edge_pairs,
                        "edge_weights": edge_weights,
                        "current": u,
                        "visited": list(settled),
                        "queue": frontier,
                        "distances": _fmt_dist(),
                    },
                )
            )
        return init, frames


class BellmanFordSimulator(_WeightedGraphBaseSimulator):
    """Deterministic Bellman-Ford simulator supporting negative edge weights and negative-cycle detection."""

    _allow_negative_weights = True

    @property
    def algorithm_id(self) -> str:
        return "bellman_ford"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("bellman_ford",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(E)",
            time_average="O(V * E)",
            time_worst="O(V * E)",
            space="O(V)",
            notes="Relaxes every edge up to V - 1 passes, then runs a V-th pass to detect negative-weight cycles.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "nodes": ["A", "B", "C", "D"],
            "edges": [
                ["A", "B", 4],
                ["A", "C", 5],
                ["B", "C", -2],
                ["B", "D", 6],
                ["C", "D", 3],
            ],
            "start": "A",
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)
        dist = {n: (0 if n == start else None) for n in nodes}
        return {
            "operation_performed": "initialize",
            "explanation": f"Set dist[{start}] = 0 and others = INF. Prepare {max(0, len(nodes) - 1)} edge-relaxation passes.",
            "variables": {"pass_num": 0, "distances": dist, "negative_cycle": False},
            "data_structure_state": {"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": [start], "queue": [], "distances": dist},
            "state": {"iteration": 0, "nodes": coords, "edges": edge_pairs, "current": start, "visited": [start], "queue": [], "distances": dist},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        init = self.initial_state(validated_input)
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)

        dist: dict[str, float] = {n: math.inf for n in nodes}
        dist[start] = 0
        frames: list[SimulationStepFrame] = []

        def _fmt_dist() -> dict[str, Any]:
            return {k: (None if math.isinf(val) else val) for k, val in dist.items()}

        def _reachable() -> list[str]:
            return [n for n in nodes if not math.isinf(dist[n])]

        v_count = len(nodes)
        for pass_num in range(1, max(1, v_count)):
            updated_nodes: list[str] = []
            changes: list[str] = []
            for u, v, w in edges:
                if not math.isinf(dist[u]) and dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
                    if v not in updated_nodes:
                        updated_nodes.append(v)
                    changes.append(f"{u}->{v}({w}): dist[{v}]={dist[v]}")

            expl = (
                f"Pass {pass_num}/{v_count - 1}: relaxed edges -> {changes or 'no distance improved (converged)'}."
            )
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="relax_all_edges_pass",
                    explanation=expl,
                    variables={
                        "pass_num": pass_num,
                        "updated_nodes": updated_nodes,
                        "changes": changes,
                        "distances": _fmt_dist(),
                        "negative_cycle": False,
                    },
                    data_structure_state={
                        "nodes": coords,
                        "edges": edge_pairs,
                        "edge_weights": edge_weights,
                        "visited": _reachable(),
                        "queue": updated_nodes,
                        "distances": _fmt_dist(),
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": coords,
                        "edges": edge_pairs,
                        "current": updated_nodes[-1] if updated_nodes else start,
                        "visited": _reachable(),
                        "queue": updated_nodes,
                        "distances": _fmt_dist(),
                    },
                )
            )
            if not changes and pass_num < v_count - 1:
                break

        # Final negative-cycle verification pass
        neg_edges: list[str] = []
        for u, v, w in edges:
            if not math.isinf(dist[u]) and dist[u] + w < dist[v]:
                neg_edges.append(f"{u}->{v}({w})")

        frames.append(
            SimulationStepFrame(
                step_index=len(frames) + 1,
                operation_performed="negative_cycle_check",
                explanation=(
                    f"V-th pass detected negative-weight cycle along {neg_edges}!"
                    if neg_edges
                    else "V-th verification pass made zero updates: no reachable negative-weight cycle exists."
                ),
                variables={
                    "pass_num": v_count,
                    "distances": _fmt_dist(),
                    "negative_cycle": bool(neg_edges),
                    "negative_cycle_edges": neg_edges,
                },
                data_structure_state={
                    "nodes": coords,
                    "edges": edge_pairs,
                    "edge_weights": edge_weights,
                    "visited": _reachable(),
                    "queue": [],
                    "distances": _fmt_dist(),
                },
                state={
                    "iteration": len(frames) + 1,
                    "nodes": coords,
                    "edges": edge_pairs,
                    "current": None,
                    "visited": _reachable(),
                    "queue": [],
                    "distances": _fmt_dist(),
                    "negative_cycle": bool(neg_edges),
                },
            )
        )
        return init, frames


class FloydWarshallSimulator(_WeightedGraphBaseSimulator):
    """Deterministic Floyd-Warshall all-pairs shortest path DP simulator."""

    _allow_negative_weights = True

    @property
    def algorithm_id(self) -> str:
        return "floyd_warshall"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("floyd_warshall",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(V^3)",
            time_average="O(V^3)",
            time_worst="O(V^3)",
            space="O(V^2)",
            notes="DP over allowed intermediate vertices k = 0..V-1 updating dist[i][j].",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "nodes": ["A", "B", "C", "D"],
            "edges": [
                ["A", "B", 3],
                ["A", "D", 7],
                ["B", "A", 8],
                ["B", "C", 2],
                ["C", "A", 5],
                ["C", "D", 1],
                ["D", "A", 2],
            ],
            "start": "A",
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)
        idx = {u: i for i, u in enumerate(nodes)}
        n = len(nodes)
        mat: list[list[Any]] = [[(0 if i == j else None) for j in range(n)] for i in range(n)]
        for u, v, w in edges:
            i, j = idx[u], idx[v]
            if mat[i][j] is None or w < mat[i][j]:
                mat[i][j] = w
        return {
            "operation_performed": "initialize_matrix",
            "explanation": f"Initialized {n}x{n} direct-edge distance matrix before allowing intermediate vertices.",
            "variables": {"k": -1, "matrix": mat, "nodes_order": nodes},
            "data_structure_state": {"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": [], "queue": [], "table": mat},
            "state": {"iteration": 0, "nodes": coords, "edges": edge_pairs, "current": None, "visited": [], "queue": [], "table": mat},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        init = self.initial_state(validated_input)
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)

        n = len(nodes)
        idx = {u: i for i, u in enumerate(nodes)}
        dist = [[(0.0 if i == j else math.inf) for j in range(n)] for i in range(n)]
        for u, v, w in edges:
            i, j = idx[u], idx[v]
            dist[i][j] = min(dist[i][j], float(w))

        def _fmt_mat() -> list[list[Any]]:
            return [
                [(None if math.isinf(val) else (int(val) if val.is_integer() else round(val, 2))) for val in row]
                for row in dist
            ]

        frames: list[SimulationStepFrame] = []
        done_intermediates: list[str] = []
        for k, k_label in enumerate(nodes):
            updates: list[str] = []
            for i in range(n):
                for j in range(n):
                    if not math.isinf(dist[i][k]) and not math.isinf(dist[k][j]):
                        cand = dist[i][k] + dist[k][j]
                        if cand < dist[i][j]:
                            dist[i][j] = cand
                            updates.append(f"{nodes[i]}->{nodes[j]}={int(cand) if cand.is_integer() else cand}")
            done_intermediates.append(k_label)
            mat_snap = _fmt_mat()
            expl = f"Pivot intermediate vertex k={k_label}: improved pairs -> {updates or 'none'}."
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="pivot_intermediate_k",
                    explanation=expl,
                    variables={
                        "k": k,
                        "pivot_vertex": k_label,
                        "updates": updates,
                        "matrix": mat_snap,
                        "negative_cycle": any(dist[i][i] < 0 for i in range(n)),
                    },
                    data_structure_state={
                        "nodes": coords,
                        "edges": edge_pairs,
                        "edge_weights": edge_weights,
                        "visited": list(done_intermediates),
                        "queue": nodes[k + 1 :],
                        "table": mat_snap,
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": coords,
                        "edges": edge_pairs,
                        "current": k_label,
                        "visited": list(done_intermediates),
                        "queue": nodes[k + 1 :],
                        "table": mat_snap,
                    },
                )
            )
        return init, frames


class PrimsMSTSimulator(_WeightedGraphBaseSimulator):
    """Deterministic Prim's Minimum Spanning Tree simulator."""

    _allow_negative_weights = True

    @property
    def algorithm_id(self) -> str:
        return "prims_algorithm"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("prims_algorithm",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O((V + E) log V)",
            time_average="O((V + E) log V)",
            time_worst="O((V + E) log V)",
            space="O(V + E)",
            notes="Grows the MST from a start vertex by repeatedly choosing the minimum-weight frontier edge.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "nodes": ["A", "B", "C", "D", "E"],
            "edges": [
                ["A", "B", 2],
                ["A", "C", 3],
                ["B", "C", 1],
                ["B", "D", 4],
                ["C", "D", 5],
                ["C", "E", 6],
                ["D", "E", 2],
            ],
            "start": "A",
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)
        return {
            "operation_performed": "initialize",
            "explanation": f"Seed MST with starting vertex {start} and push all incident frontier edges to min-heap.",
            "variables": {"mst_edges": [], "total_weight": 0, "in_mst": [start]},
            "data_structure_state": {"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": [start], "queue": []},
            "state": {"iteration": 0, "nodes": coords, "edges": edge_pairs, "current": start, "visited": [start], "queue": [], "total_weight": 0},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        start = validated_input["start"]
        init = self.initial_state(validated_input)
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, edges)

        adj: dict[str, list[tuple[str, float | int]]] = {n: [] for n in nodes}
        for u, v, w in edges:
            adj[u].append((v, w))
            adj[v].append((u, w))

        in_mst_set: set[str] = {start}
        in_mst: list[str] = [start]
        mst_edges: list[list[Any]] = []
        total_weight: float = 0
        pq: list[tuple[float | int, str, str]] = [(w, start, v) for v, w in adj[start]]
        heapq.heapify(pq)
        frames: list[SimulationStepFrame] = []

        while pq and len(in_mst) < len(nodes):
            w, u, v = heapq.heappop(pq)
            if v in in_mst_set:
                frames.append(
                    SimulationStepFrame(
                        step_index=len(frames) + 1,
                        operation_performed="skip_internal_edge",
                        explanation=f"Pop edge {u}-{v} (weight {w}), skip because {v} is already in MST.",
                        variables={"current": v, "mst_edges": list(mst_edges), "total_weight": total_weight, "in_mst": list(in_mst)},
                        data_structure_state={"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": list(in_mst), "queue": sorted({y for _, _, y in pq if y not in in_mst_set})},
                        state={"iteration": len(frames) + 1, "nodes": coords, "edges": edge_pairs, "current": u, "visited": list(in_mst), "queue": sorted({y for _, _, y in pq if y not in in_mst_set}), "total_weight": total_weight},
                    )
                )
                continue

            in_mst_set.add(v)
            in_mst.append(v)
            mst_edges.append([u, v, w])
            total_weight += w
            for nxt, nw in adj[v]:
                if nxt not in in_mst_set:
                    heapq.heappush(pq, (nw, v, nxt))
            frontier = sorted({y for _, _, y in pq if y not in in_mst_set})
            w_clean = int(total_weight) if float(total_weight).is_integer() else total_weight
            expl = f"Select cheapest cut edge {u}-{v} (weight {w}); MST weight={w_clean}, vertices={in_mst}."
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed="add_mst_edge",
                    explanation=expl,
                    variables={"current": v, "selected_edge": [u, v, w], "mst_edges": list(mst_edges), "total_weight": w_clean, "in_mst": list(in_mst)},
                    data_structure_state={"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": list(in_mst), "queue": frontier, "mst_edges": list(mst_edges)},
                    state={"iteration": len(frames) + 1, "nodes": coords, "edges": edge_pairs, "current": v, "visited": list(in_mst), "queue": frontier, "total_weight": w_clean},
                )
            )
        return init, frames


class KruskalsMSTSimulator(_WeightedGraphBaseSimulator):
    """Deterministic Kruskal's Minimum Spanning Tree simulator using sorted edges and Union-Find."""

    _allow_negative_weights = True

    @property
    def algorithm_id(self) -> str:
        return "kruskals_algorithm"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("kruskals_algorithm",)

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(E log E)",
            time_average="O(E log E)",
            time_worst="O(E log E)",
            space="O(V)",
            notes="Sorts edges ascending by weight and unites disjoint components via DSU.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "nodes": ["A", "B", "C", "D", "E"],
            "edges": [
                ["A", "B", 2],
                ["A", "C", 3],
                ["B", "C", 1],
                ["B", "D", 4],
                ["C", "D", 5],
                ["C", "E", 6],
                ["D", "E", 2],
            ],
            "start": "A",
        }

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        sorted_edges = sorted(edges, key=lambda e: (e[2], e[0], e[1]))
        coords, edge_pairs, edge_weights = self._weighted_payload(nodes, sorted_edges)
        return {
            "operation_performed": "sort_edges",
            "explanation": f"Sort {len(sorted_edges)} edges by non-decreasing weight and initialize singleton DSU sets.",
            "variables": {"sorted_edges": sorted_edges, "mst_edges": [], "total_weight": 0},
            "data_structure_state": {"nodes": coords, "edges": edge_pairs, "edge_weights": edge_weights, "visited": [], "queue": []},
            "state": {"iteration": 0, "nodes": coords, "edges": edge_pairs, "current": None, "visited": [], "queue": [], "total_weight": 0},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        nodes = validated_input["nodes"]
        edges = validated_input["edges"]
        init = self.initial_state(validated_input)
        sorted_edges = sorted(edges, key=lambda e: (e[2], e[0], e[1]))
        coords, _, edge_weights = self._weighted_payload(nodes, sorted_edges)

        parent = {n: n for n in nodes}
        rank = {n: 0 for n in nodes}

        def _find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def _union(a: str, b: str) -> bool:
            ra, rb = _find(a), _find(b)
            if ra == rb:
                return False
            if rank[ra] < rank[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            if rank[ra] == rank[rb]:
                rank[ra] += 1
            return True

        mst_edges: list[list[Any]] = []
        connected_nodes: list[str] = []
        connected_set: set[str] = set()
        total_weight: float = 0
        frames: list[SimulationStepFrame] = []

        for u, v, w in sorted_edges:
            merged = _union(u, v)
            if merged:
                mst_edges.append([u, v, w])
                total_weight += w
                for endpoint in (u, v):
                    if endpoint not in connected_set:
                        connected_set.add(endpoint)
                        connected_nodes.append(endpoint)
            w_clean = int(total_weight) if float(total_weight).is_integer() else total_weight
            action = "accept_edge" if merged else "reject_cycle_edge"
            expl = (
                f"Edge {u}-{v} (weight {w}): ACCEPT (unites distinct sets). Total MST weight={w_clean}."
                if merged
                else f"Edge {u}-{v} (weight {w}): REJECT (same root {_find(u)} — would form a cycle)."
            )
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed=action,
                    explanation=expl,
                    variables={
                        "candidate_edge": [u, v, w],
                        "accepted": merged,
                        "mst_edges": list(mst_edges),
                        "total_weight": w_clean,
                        "parent": dict(parent),
                    },
                    data_structure_state={
                        "nodes": coords,
                        "edges": [[e[0], e[1]] for e in mst_edges],
                        "edge_weights": edge_weights,
                        "visited": list(connected_nodes),
                        "queue": [] if merged else [u, v],
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": coords,
                        "edges": [[e[0], e[1]] for e in mst_edges],
                        "current": v,
                        "visited": list(connected_nodes),
                        "queue": [] if merged else [u, v],
                        "total_weight": w_clean,
                    },
                )
            )
            if len(mst_edges) == max(0, len(nodes) - 1):
                break
        return init, frames


class UnionFindSimulator(AlgorithmSimulator):
    """Deterministic Disjoint Set Union (Union-Find) with path compression and union by rank."""

    @property
    def algorithm_id(self) -> str:
        return "union_find"

    @property
    def topic_ids(self) -> tuple[str, ...]:
        return ("union_find", "graph_dsu", "disjoint_set_union")

    @property
    def viz_type(self) -> str:
        return "graph_bfs"

    @property
    def complexity_metadata(self) -> ComplexityMetadata:
        return ComplexityMetadata(
            time_best="O(1)",
            time_average="O(alpha(n))",
            time_worst="O(alpha(n)) amortized",
            space="O(n)",
            notes="Path compression + union by rank keeps disjoint-set trees nearly flat.",
        )

    def default_input(self) -> dict[str, Any]:
        return {
            "vertices": ["0", "1", "2", "3", "4", "5"],
            "operations": [
                ["union", "0", "1"],
                ["union", "2", "3"],
                ["union", "1", "3"],
                ["connected", "0", "3"],
                ["union", "4", "5"],
                ["connected", "0", "5"],
            ],
        }

    def input_schema_description(self) -> str:
        return '{"vertices": ["0", "1", ...], "operations": [["union"|"find"|"connected", u, v?], ...]}'

    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        if not raw_input:
            return self.default_input()
        verts = raw_input.get("vertices")
        ops = raw_input.get("operations")
        if not isinstance(verts, list) or not (1 <= len(verts) <= 26):
            raise ValidationAppError("Invalid DSU vertices.", [{"field": "vertices", "issue": "Provide 1 to 26 vertex IDs."}])
        if not isinstance(ops, list) or not (1 <= len(ops) <= 40):
            raise ValidationAppError("Invalid DSU operations.", [{"field": "operations", "issue": "Provide 1 to 40 operations."}])
        vset = {str(v) for v in verts}
        clean_ops: list[list[str]] = []
        for idx, op in enumerate(ops):
            if not isinstance(op, (list, tuple)) or len(op) < 2:
                raise ValidationAppError("Invalid DSU op.", [{"field": f"operations[{idx}]", "issue": "Use ['union'|'connected', u, v] or ['find', u]."}])
            kind = str(op[0]).lower()
            if kind == "find":
                u = str(op[1])
                if u not in vset:
                    raise ValidationAppError("Unknown vertex.", [{"field": f"operations[{idx}][1]", "issue": f"Vertex '{u}' not found."}])
                clean_ops.append(["find", u])
            elif kind in {"union", "connected"} and len(op) >= 3:
                u, v = str(op[1]), str(op[2])
                if u not in vset or v not in vset:
                    raise ValidationAppError("Unknown vertex.", [{"field": f"operations[{idx}]", "issue": "Operands must exist in vertices."}])
                clean_ops.append([kind, u, v])
            else:
                raise ValidationAppError("Unsupported DSU op.", [{"field": f"operations[{idx}]", "issue": f"Unsupported operation '{kind}'."}])
        return {"vertices": [str(v) for v in verts], "operations": clean_ops}

    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        verts = validated_input["vertices"]
        coords = _layout_vertices(verts)
        parent = {v: v for v in verts}
        rank = {v: 0 for v in verts}
        return {
            "operation_performed": "initialize",
            "explanation": f"Initialized {len(verts)} singleton sets (each element is its own parent).",
            "variables": {"parent": parent, "rank": rank, "components": len(verts)},
            "data_structure_state": {"nodes": coords, "edges": [], "visited": [], "queue": []},
            "state": {"iteration": 0, "nodes": coords, "edges": [], "current": None, "visited": [], "queue": [], "components": len(verts)},
        }

    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        verts = validated_input["vertices"]
        ops = validated_input["operations"]
        init = self.initial_state(validated_input)
        coords = _layout_vertices(verts)

        parent = {v: v for v in verts}
        rank = {v: 0 for v in verts}
        components = len(verts)

        def _find(x: str) -> str:
            if parent[x] != x:
                parent[x] = _find(parent[x])
            return parent[x]

        def _tree_edges() -> list[list[str]]:
            return [[child, p] for child, p in parent.items() if child != p]

        frames: list[SimulationStepFrame] = []
        for op in ops:
            kind = op[0]
            result: Any = None
            active: list[str]
            if kind == "find":
                u = op[1]
                root = _find(u)
                result = root
                active = [u, root] if root != u else [u]
                expl = f"find({u}) -> root={root} (path compressed). Components={components}."
            elif kind == "connected":
                u, v = op[1], op[2]
                ru, rv = _find(u), _find(v)
                result = ru == rv
                active = [u, v]
                expl = f"connected({u}, {v}) -> find({u})={ru}, find({v})={rv} => {result}."
            else:
                u, v = op[1], op[2]
                ru, rv = _find(u), _find(v)
                if ru == rv:
                    result = False
                    active = [u, v]
                    expl = f"union({u}, {v}): already in the same component (root {ru}). Components={components}."
                else:
                    if rank[ru] < rank[rv]:
                        ru, rv = rv, ru
                    parent[rv] = ru
                    if rank[ru] == rank[rv]:
                        rank[ru] += 1
                    components -= 1
                    result = True
                    active = [ru, rv]
                    expl = f"union({u}, {v}): attached root {rv} under {ru} by rank. Components={components}."

            roots = sorted({v for v in verts if parent[v] == v})
            edges_snap = _tree_edges()
            frames.append(
                SimulationStepFrame(
                    step_index=len(frames) + 1,
                    operation_performed=kind,
                    explanation=expl,
                    variables={
                        "operation": op,
                        "result": result,
                        "parent": dict(parent),
                        "rank": dict(rank),
                        "components": components,
                    },
                    data_structure_state={
                        "nodes": coords,
                        "edges": edges_snap,
                        "visited": active,
                        "queue": roots,
                    },
                    state={
                        "iteration": len(frames) + 1,
                        "nodes": coords,
                        "edges": edges_snap,
                        "current": active[0],
                        "visited": active,
                        "queue": roots,
                        "components": components,
                    },
                )
            )
        return init, frames
