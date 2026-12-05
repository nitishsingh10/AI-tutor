"""Typed, extensible visualization specification contracts."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class VisualizationMode(str, Enum):
    PRACTICE_OVERVIEW = "practice_overview"  # Non-revealing problem display only
    GUIDED_STEP_FOCUS = "guided_step_focus"  # Clue-bearing partial step (counts as hint)
    FULL_SOLUTION_TRACE = "full_solution_trace"  # Complete interactive trace after reveal/success


class ArrayElementState(str, Enum):
    ACTIVE = "active"
    MID = "mid"
    FOUND = "found"
    DISCARDED = "discarded"


class BinarySearchVizState(BaseModel):
    """Deterministic state of a single Binary Search step."""

    iteration: int
    low: int | None = None
    high: int | None = None
    mid: int | None = None
    mid_value: int | None = None
    target: int
    comparison: str = ""
    decision: str = ""
    next_low: int | None = None
    next_high: int | None = None
    found: bool = False
    inspected_count: int = 0
    element_states: list[ArrayElementState] = Field(default_factory=list)


class VisualizationStep(BaseModel):
    """A generic, extensible step frame for algorithm visualization."""

    step_index: int
    title: str
    narration: str
    state: dict[str, Any]


class VisualizationSpec(BaseModel):
    """Reusable specification consumed by the React visualization renderer."""

    viz_type: str = "binary_search"
    mode: VisualizationMode
    title: str
    array: list[Any] = Field(default_factory=list)
    target: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    steps: list[VisualizationStep] = Field(default_factory=list)
    active_step_index: int = 0
    is_spoiler_free: bool = True
    counts_as_hint: bool = False
