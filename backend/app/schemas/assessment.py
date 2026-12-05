"""Structured assessment creation, answering, and semantic evaluation schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

QuestionType = Literal[
    "conceptual",
    "mcq",
    "code_tracing",
    "complexity_analysis",
    "code_implementation",
    "debugging",
    "application",
]


class AssessmentQuestionPublic(BaseModel):
    question_id: str
    question_type: QuestionType
    prompt: str
    options: list[str] = Field(default_factory=list)
    code_snippet: str | None = None
    language: str | None = None
    max_score: float = 1.0
    rubric_dimensions: list[str] = Field(default_factory=list)


class CreateAssessmentRequest(BaseModel):
    topic_id: str | None = Field(default=None, max_length=96)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    question_types: list[QuestionType] | None = None
    question_count: int = Field(default=3, ge=1, le=8)


class AssessmentPublicResponse(BaseModel):
    assessment_id: str
    session_id: str | None = None
    topic_id: str
    title: str
    difficulty: str
    status: Literal["in_progress", "completed"]
    questions: list[AssessmentQuestionPublic]
    overall_score: float | None = None
    understanding_level: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class SubmitAnswerItem(BaseModel):
    question_id: str = Field(min_length=1, max_length=64)
    answer_text: str = Field(default="", max_length=8000)
    selected_option: str | None = Field(default=None, max_length=255)
    code: str | None = Field(default=None, max_length=12000)


class SubmitAnswersRequest(BaseModel):
    answers: list[SubmitAnswerItem] = Field(min_length=1, max_length=20)


class AnswerEvaluationResult(BaseModel):
    question_id: str
    question_type: QuestionType
    is_correct: bool
    score: float
    max_score: float
    feedback: str
    misconceptions_detected: list[dict[str, Any]] = Field(default_factory=list)
    rubric_breakdown: dict[str, Any] = Field(default_factory=dict)
    deterministic_checks: dict[str, Any] = Field(default_factory=dict)
    evaluated_by: Literal["deterministic", "semantic_ai", "hybrid", "rubric_fallback"]


class AssessmentResultsResponse(BaseModel):
    assessment_id: str
    topic_id: str
    status: Literal["in_progress", "completed"]
    overall_score: float
    total_earned: float
    total_possible: float
    understanding_level: str
    summary_feedback: str
    results: list[AnswerEvaluationResult]
    recommended_next_step: str
    completed_at: datetime | None = None
