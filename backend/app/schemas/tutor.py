"""AI Tutor messaging and SSE streaming public schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.session import LearningMode


class PedagogicalIntent(str, Enum):
    EXPLAIN = "explain"
    QUESTION = "question"
    HINT = "hint"
    CORRECT = "correct"
    COMPARE = "compare"
    DEMONSTRATE = "demonstrate"
    ASSESS = "assess"
    REDIRECT = "redirect"


class DetectedMisconception(BaseModel):
    code: str
    title: str
    confidence: float = Field(ge=0.0, le=1.0)
    remediation_focus: str


class SuggestedAction(BaseModel):
    action_type: Literal[
        "run_simulation",
        "open_lesson",
        "try_practice_problem",
        "request_hint",
        "take_assessment",
        "switch_mode",
        "retry_step",
    ]
    label: str
    target_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class TutorReferences(BaseModel):
    topic_id: str | None = None
    lesson_ids: list[str] = Field(default_factory=list)
    problem_ids: list[str] = Field(default_factory=list)
    simulation_algorithm_id: str | None = None


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=6000)
    code: str | None = Field(default=None, max_length=12000)
    language: Literal["python", "javascript", "cpp", "java"] | None = None
    mode: LearningMode | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    request_id: str | None = Field(default=None, max_length=128)


class TutorMessageResponse(BaseModel):
    message_id: str
    session_id: str
    role: Literal["learner", "tutor", "system"]
    content: str
    mode: LearningMode
    pedagogical_intent: PedagogicalIntent
    code_snippet: str | None = None
    language: str | None = None
    identified_concepts: list[str] = Field(default_factory=list)
    misconceptions: list[DetectedMisconception] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    references: TutorReferences = Field(default_factory=TutorReferences)
    is_fallback: bool = False
    fallback_notice: str | None = None
    created_at: datetime


class MessagesListResponse(BaseModel):
    session_id: str
    messages: list[TutorMessageResponse]


# SSE Event Payloads (not wrapped in standard JSON envelope)
class SSEMessageStart(BaseModel):
    message_id: str
    session_id: str
    mode: LearningMode
    created_at: datetime


class SSEContentDelta(BaseModel):
    message_id: str
    delta: str
    index: int


class SSETutorState(BaseModel):
    session_id: str
    mode: LearningMode
    pedagogical_intent: PedagogicalIntent
    identified_concepts: list[str] = Field(default_factory=list)
    misconceptions: list[DetectedMisconception] = Field(default_factory=list)
    suggested_actions: list[SuggestedAction] = Field(default_factory=list)
    references: TutorReferences = Field(default_factory=TutorReferences)
    is_fallback: bool = False
    fallback_notice: str | None = None


class SSEMessageComplete(BaseModel):
    message_id: str
    session_id: str
    user_message: TutorMessageResponse
    tutor_message: TutorMessageResponse


class SSEErrorPayload(BaseModel):
    code: str
    message: str
    retryable: bool = False
