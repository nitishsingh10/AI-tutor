"""Central Simulator Registry mapping topic IDs and algorithm IDs to deterministic simulators."""

from __future__ import annotations

from app.core.errors import CapabilityUnsupportedError
from app.simulators.arrays_windows import SlidingWindowSimulator, TwoPointersSimulator
from app.simulators.base import AlgorithmSimulator
from app.simulators.graphs import (
    BellmanFordSimulator,
    ConnectedComponentsSimulator,
    DijkstrasSimulator,
    FloydWarshallSimulator,
    GraphCycleDetectionSimulator,
    KruskalsMSTSimulator,
    PrimsMSTSimulator,
    TopologicalSortSimulator,
    UnionFindSimulator,
)
from app.simulators.linear_structures import (
    ExpressionEvaluationSimulator,
    LinkedListOperationsSimulator,
    QueueOperationsSimulator,
    StackOperationsSimulator,
)
from app.simulators.recursion_dp import (
    DPClimbingStairsSimulator,
    DPCoinChangeSimulator,
    DPGridSimulator,
    DPKnapsackSimulator,
    RecursionSimulator,
)
from app.simulators.searching import (
    BinarySearchSimulator,
    LinearSearchSimulator,
    LowerUpperBoundSimulator,
)
from app.simulators.sorting import (
    BubbleSortSimulator,
    InsertionSortSimulator,
    MergeSortSimulator,
    QuickSortSimulator,
    SelectionSortSimulator,
)
from app.simulators.trees_graphs import (
    GraphBFSSimulator,
    GraphDFSSimulator,
    TreeTraversalSimulator,
)


class SimulatorRegistry:
    """Registry decoupling API/Tutor layers from individual simulator implementations."""

    def __init__(self) -> None:
        self._by_algorithm: dict[str, AlgorithmSimulator] = {}
        self._by_topic: dict[str, AlgorithmSimulator] = {}

    def register(self, simulator: AlgorithmSimulator) -> None:
        self._by_algorithm[simulator.algorithm_id] = simulator
        for tid in simulator.topic_ids:
            self._by_topic[tid] = simulator

    def get(self, identifier: str) -> AlgorithmSimulator:
        if identifier in self._by_algorithm:
            return self._by_algorithm[identifier]
        if identifier in self._by_topic:
            return self._by_topic[identifier]
        raise CapabilityUnsupportedError(
            f"Deterministic simulator is not implemented for '{identifier}'.",
            code="SIMULATOR_NOT_SUPPORTED",
        )

    def supports(self, identifier: str) -> bool:
        return identifier in self._by_algorithm or identifier in self._by_topic

    def list_supported_algorithms(self) -> list[str]:
        return sorted(self._by_algorithm.keys())


def create_default_simulator_registry() -> SimulatorRegistry:
    reg = SimulatorRegistry()
    simulators: list[AlgorithmSimulator] = [
        BinarySearchSimulator(),
        LinearSearchSimulator(),
        LowerUpperBoundSimulator(),
        TwoPointersSimulator(),
        SlidingWindowSimulator(),
        BubbleSortSimulator(),
        SelectionSortSimulator(),
        InsertionSortSimulator(),
        MergeSortSimulator(),
        QuickSortSimulator(),
        StackOperationsSimulator(),
        QueueOperationsSimulator(),
        ExpressionEvaluationSimulator(),
        LinkedListOperationsSimulator("traversal"),
        LinkedListOperationsSimulator("mutate"),
        LinkedListOperationsSimulator("reversal"),
        TreeTraversalSimulator("preorder"),
        TreeTraversalSimulator("inorder"),
        TreeTraversalSimulator("postorder"),
        TreeTraversalSimulator("level_order"),
        GraphBFSSimulator(),
        GraphDFSSimulator(),
        ConnectedComponentsSimulator(),
        GraphCycleDetectionSimulator(),
        TopologicalSortSimulator(),
        DijkstrasSimulator(),
        BellmanFordSimulator(),
        FloydWarshallSimulator(),
        PrimsMSTSimulator(),
        KruskalsMSTSimulator(),
        UnionFindSimulator(),
        RecursionSimulator(),
        DPClimbingStairsSimulator(),
        DPCoinChangeSimulator(),
        DPKnapsackSimulator(),
        DPGridSimulator(),
    ]
    for sim in simulators:
        reg.register(sim)
    return reg
