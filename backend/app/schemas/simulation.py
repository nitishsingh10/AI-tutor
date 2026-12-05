"""Deterministic simulator and visualization trace schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ComplexityMetadata(BaseModel):
    time_best: str
    time_average: str
    time_worst: str
    space: str
    notes: str = ""


class SimulationStepFrame(BaseModel):
    step_index: int = Field(ge=1)
    operation_performed: str
    explanation: str
    variables: dict[str, Any] = Field(default_factory=dict)
    data_structure_state: dict[str, Any] = Field(default_factory=dict)
    state: dict[str, Any] = Field(default_factory=dict)


class CreateSimulationRequest(BaseModel):
    topic_id: str | None = Field(default=None, max_length=96)
    algorithm_id: str | None = Field(default=None, max_length=96)
    session_id: str | None = Field(default=None, max_length=64)
    input_data: dict[str, Any] | None = None
    start_at_step: int = Field(default=0, ge=0)


class StepSimulationRequest(BaseModel):
    direction: Literal["forward", "backward", "goto"] = "forward"
    step_index: int | None = Field(default=None, ge=0)


class SimulationTraceResponse(BaseModel):
    simulation_id: str
    algorithm_id: str
    topic_id: str
    viz_type: str
    input: dict[str, Any]
    current_step: int = Field(ge=0)
    total_steps: int = Field(ge=0)
    current_state: dict[str, Any]
    operation_performed: str
    variables: dict[str, Any] = Field(default_factory=dict)
    data_structure_state: dict[str, Any] = Field(default_factory=dict)
    explanation: str
    completion_status: Literal["ready", "in_progress", "completed"]
    is_completed: bool
    complexity_metadata: ComplexityMetadata
    steps: list[SimulationStepFrame] = Field(default_factory=list)
    is_deterministic: bool = True
    created_at: datetime
    updated_at: datetime


class TopicVisualizationResponse(BaseModel):
    topic_id: str
    supported: bool
    algorithm_id: str | None = None
    viz_type: str | None = None
    default_input: dict[str, Any] | None = None
    input_schema_description: str = ""
    sample_trace: SimulationTraceResponse | None = None
    message: str = ""
