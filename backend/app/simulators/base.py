"""Standard abstract interface for all deterministic DSA algorithm simulators."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.contracts.assessment import DeterministicVerification
from app.schemas.simulation import ComplexityMetadata, SimulationStepFrame


class AlgorithmSimulator(ABC):
    """Unified contract for input validation, trace execution, and verification."""

    @property
    @abstractmethod
    def algorithm_id(self) -> str:
        """Stable identifier for this simulator algorithm."""

    @property
    @abstractmethod
    def topic_ids(self) -> tuple[str, ...]:
        """Curriculum topic IDs served by this simulator."""

    @property
    @abstractmethod
    def viz_type(self) -> str:
        """Frontend visualization renderer category."""

    @property
    @abstractmethod
    def complexity_metadata(self) -> ComplexityMetadata:
        """Asymptotic time and space complexity metadata."""

    @abstractmethod
    def default_input(self) -> dict[str, Any]:
        """Return safe default input for instant demo / visualization."""

    @abstractmethod
    def input_schema_description(self) -> str:
        """Human-readable description of accepted input fields and limits."""

    @abstractmethod
    def validate_input(self, raw_input: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalize raw user input, raising ValidationAppError on bad input."""

    @abstractmethod
    def initial_state(self, validated_input: dict[str, Any]) -> dict[str, Any]:
        """Build step-0 state before the first execution step."""

    @abstractmethod
    def execute(self, validated_input: dict[str, Any]) -> tuple[dict[str, Any], list[SimulationStepFrame]]:
        """Execute deterministically and return (initial_state, list_of_step_frames)."""

    def verify_claims(
        self,
        validated_input: dict[str, Any],
        claimed_facts: dict[str, Any],
    ) -> DeterministicVerification:
        """Verify objective learner claims against the deterministic trace.

        Must NEVER return verified=True unless actual objective claims were checked
        and confirmed against the simulator output.
        """
        return DeterministicVerification(
            verified=False,
            extracted_claims=claimed_facts,
            mismatches=[],
            confirmed_points=[],
            missing_trace_elements=["deterministic claim verification not implemented for this algorithm"],
        )
