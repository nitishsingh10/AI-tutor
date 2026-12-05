"""Learning session public request and response schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class LearningMode(str, Enum):
    TEACHING = "teaching"
    GUIDED = "guided"
    PRACTICE = "practice"
    DEBUGGING = "debugging"
    REVISION = "revision"
    DEEP_DIVE = "deep_dive"


class LearnerLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class SessionStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"


class CreateSessionV1Request(BaseModel):
    topic_id: str | None = Field(default="binary_search", max_length=96)
    custom_topic: str | None = Field(default=None, max_length=160)
    custom_question: str | None = Field(default=None, max_length=2000)
    language: Literal["python", "javascript", "cpp", "java"] = "python"
    learner_level: LearnerLevel = LearnerLevel.BEGINNER
    learning_mode: LearningMode = LearningMode.TEACHING
    current_lesson_id: str | None = Field(default=None, max_length=96)


class UpdateSessionV1Request(BaseModel):
    language: Literal["python", "javascript", "cpp", "java"] | None = None
    learner_level: LearnerLevel | None = None
    learning_mode: LearningMode | None = None
    current_lesson_id: str | None = Field(default=None, max_length=96)


class SessionResponse(BaseModel):
    session_id: str
    user_id: str
    topic_id: str | None = None
    topic_title: str
    custom_topic: str | None = None
    custom_question: str | None = None
    language: str
    learner_level: LearnerLevel
    current_lesson_id: str | None = None
    learning_mode: LearningMode
    status: SessionStatus
    turns_used: int
    max_turns: int = 3
    hints_used: int
    message_count: int
    lessons_started: list[str] = Field(default_factory=list)
    lessons_completed: list[str] = Field(default_factory=list)
    active_simulation_id: str | None = None
    simulator_state: dict[str, Any] | None = None
    misconceptions_observed: list[str] = Field(default_factory=list)
    progress_snapshot: dict[str, Any] = Field(default_factory=dict)
    summary: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
