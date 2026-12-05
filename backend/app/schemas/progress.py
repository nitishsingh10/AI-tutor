"""Progress tracking, history, weak topics, mastery, and recommendations schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

MasteryLevel = Literal["not_started", "in_progress", "practicing", "proficient", "mastered"]


class TopicProgressItem(BaseModel):
    topic_id: str
    topic_title: str
    category_id: str
    status: MasteryLevel
    lessons_started_count: int
    lessons_completed_count: int
    sessions_count: int
    messages_count: int
    simulations_count: int
    problems_attempted: int
    problems_solved: int
    assessments_completed: int
    average_assessment_score: float
    best_assessment_score: float
    hints_requested: int
    misconception_counts: dict[str, int] = Field(default_factory=dict)
    needs_revision: bool
    last_activity_at: datetime


class ProgressSummaryResponse(BaseModel):
    user_id: str
    topics_started: int
    topics_mastered: int
    total_sessions: int
    total_problems_solved: int
    total_assessments_completed: int
    topics: list[TopicProgressItem] = Field(default_factory=list)


class HistoryEventItem(BaseModel):
    event_id: str
    event_type: str
    topic_id: str | None = None
    session_id: str | None = None
    event_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class RecommendationItem(BaseModel):
    topic_id: str
    title: str
    category_id: str
    difficulty: str
    reason: str
    priority: int
    action_type: Literal["start_featured", "revise_weak_topic", "continue_progress", "learn_next_topic"]
    prerequisites_satisfied: bool


class WeakTopicItem(BaseModel):
    topic_id: str
    title: str
    category_id: str
    average_assessment_score: float
    problems_attempted: int
    problems_solved: int
    misconception_counts: dict[str, int] = Field(default_factory=dict)
    reason: str


class MasteryRecordItem(BaseModel):
    topic_id: str
    topic_title: str
    mastery_level: MasteryLevel
    mastery_score: float = Field(ge=0.0, le=1.0)
    verified_criteria: list[str] = Field(default_factory=list)
    missing_criteria: list[str] = Field(default_factory=list)
    achieved_at: datetime | None = None


class MasteryOverviewResponse(BaseModel):
    user_id: str
    mastered_count: int
    proficient_count: int
    in_progress_count: int
    records: list[MasteryRecordItem] = Field(default_factory=list)
