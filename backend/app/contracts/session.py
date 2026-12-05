"""Session state and HTTP API interaction contracts."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.contracts.assessment import AssessmentResult
from app.contracts.tutor import LearningSummary, TutorAction, UnderstandingLevel
from app.contracts.visualization import VisualizationSpec


class RunStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"


class TurnRecord(BaseModel):
    """Immutable record of one learner-tutor exchange."""

    turn_number: int = Field(ge=1, le=3)
    learner_message: str
    action: TutorAction
    hint_number: int | None = None
    tutor_message: str
    worked_solution: str | None = None
    assessment: AssessmentResult | None = None
    is_fallback: bool = False


class SessionState(BaseModel):
    """Authoritative server-side state for an anonymous learning run."""

    session_id: str
    module_id: str
    run_status: RunStatus = RunStatus.ACTIVE
    turns_used: int = Field(default=0, ge=0, le=3)
    max_turns: int = 3
    hints_used: int = Field(default=0, ge=0, le=2)
    max_hints: int = 2
    clarification_used: bool = False
    max_clarifications: int = 1
    solution_revealed: bool = False
    understanding_level: UnderstandingLevel | None = None
    summary: LearningSummary | None = None
    worked_solution: str | None = None
    misconceptions_observed: list[str] = Field(default_factory=list)
    missing_criteria: list[str] = Field(default_factory=list)
    history: list[TurnRecord] = Field(default_factory=list)
    visualization: VisualizationSpec | None = None
    processed_request_ids: dict[str, dict[str, Any]] = Field(default_factory=dict)


class CreateSessionRequest(BaseModel):
    """Optional parameters when starting a new learning session."""

    module_id: str | None = None
    custom_question: str | None = Field(default=None, max_length=2000)
    custom_topic: str | None = Field(default=None, max_length=120)


class InteractionRequest(BaseModel):
    """Request payload for submitting a learner turn or action."""

    message: str = ""
    action: str = Field(default="submit", description="submit | show_solution")
    request_id: str | None = Field(default=None, max_length=128)


class InteractionResponse(BaseModel):
    """Safe, structured response returned to the frontend."""

    session_id: str
    module_id: str
    run_status: RunStatus
    turns_used: int
    max_turns: int
    turns_remaining: int
    hints_used: int
    max_hints: int
    hints_remaining: int
    clarification_used: bool
    max_clarifications: int
    solution_revealed: bool
    action: TutorAction
    hint_number: int | None = None
    tutor_message: str
    worked_solution: str | None = None
    understanding_level: UnderstandingLevel | None = None
    summary: LearningSummary | None = None
    visualization: VisualizationSpec
    history: list[TurnRecord]
    problem: dict[str, Any]
    provider_status: str = "live"
    is_fallback: bool = False
    fallback_notice: str | None = None
