"""Typed contracts for AI assessment, misconception detection, and deterministic verification."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AssessmentClassification(str, Enum):
    CORRECT = "correct"
    PARTIALLY_CORRECT = "partially_correct"
    INCORRECT = "incorrect"
    CLARIFICATION_NEEDED = "clarification_needed"
    OFF_TOPIC = "off_topic"
    EMPTY = "empty"
    PROMPT_INJECTION = "prompt_injection"
    SHOW_SOLUTION = "show_solution"


class CheckpointEvidence(BaseModel):
    """Assessment of a single rubric checkpoint with direct learner quote/evidence."""

    checkpoint_id: str
    status: str = Field(description="demonstrated | partial | missing | incorrect")
    evidence: str = ""


class MisconceptionFinding(BaseModel):
    """Identified conceptual or procedural misconception with evidence."""

    code: str
    title: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: str
    remediation_focus: str


class DeterministicVerification(BaseModel):
    """Result from checking objective learner/AI claims against the reference simulator."""

    verified: bool
    extracted_claims: dict[str, Any] = Field(default_factory=dict)
    mismatches: list[str] = Field(default_factory=list)
    confirmed_points: list[str] = Field(default_factory=list)
    missing_trace_elements: list[str] = Field(default_factory=list)


class AssessmentResult(BaseModel):
    """Multi-dimensional structured evaluation of a learner submission."""

    classification: AssessmentClassification
    is_correct: bool
    completeness_score: float = Field(ge=0.0, le=1.0)
    conceptual_understanding_score: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    needs_clarification: bool = False
    clarification_reason: str = ""
    checkpoint_evidence: list[CheckpointEvidence] = Field(default_factory=list)
    misconceptions: list[MisconceptionFinding] = Field(default_factory=list)
    missing_elements: list[str] = Field(default_factory=list)
    demonstrated_strengths: list[str] = Field(default_factory=list)
    reasoning_summary: str = ""
    claimed_trace: dict[str, Any] = Field(default_factory=dict)
    deterministic_verification: DeterministicVerification | None = None
    ambiguity_flags: list[str] = Field(default_factory=list)
    critique_invoked: bool = False


class CritiqueReview(BaseModel):
    """Independent secondary critique pass for borderline or contradictory assessments."""

    agrees_with_primary: bool
    revised_classification: AssessmentClassification
    contradictions_found: list[str] = Field(default_factory=list)
    adjusted_confidence: float = Field(ge=0.0, le=1.0)
    critique_notes: str = ""
