"""Typed contracts for tutoring policy decisions, Socratic output, and final summary."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class TutorAction(str, Enum):
    ASK_CLARIFICATION = "ask_clarification"
    GIVE_HINT = "give_hint"
    REDIRECT = "redirect"
    REVEAL_SOLUTION = "reveal_solution"
    COMPLETE_SUMMARY = "complete_summary"


class UnderstandingLevel(str, Enum):
    DEMONSTRATED_UNDERSTANDING = "Demonstrated Understanding"
    DEVELOPING = "Developing"
    GETTING_STARTED = "Getting Started"


class PolicyDecision(BaseModel):
    """Authoritative decision produced by the deterministic TutoringPolicyEngine."""

    action: TutorAction
    hint_number: int | None = Field(default=None, ge=1, le=2)
    next_turn_number: int = Field(ge=1, le=3)
    next_hints_used: int = Field(ge=0, le=2)
    next_clarification_used: bool
    run_completed: bool
    solution_revealed: bool
    understanding_level: UnderstandingLevel | None = None
    allow_full_visualization: bool = False
    allow_guided_visualization: bool = False
    reason_code: str


class LearningSummary(BaseModel):
    """Final run summary strictly obeying competition assessment & recommendation rules."""

    understanding_level: UnderstandingLevel
    label_explanation: str
    demonstrated_strengths: list[str] = Field(default_factory=list)
    missing_understanding: list[str] = Field(default_factory=list)
    next_step_recommendation: str


class TutorResponse(BaseModel):
    """Validated AI-generated pedagogical response before final assembly."""

    message: str
    contains_clue: bool = False
    target_gap: str = ""
    worked_solution: str | None = None
    summary: LearningSummary | None = None
