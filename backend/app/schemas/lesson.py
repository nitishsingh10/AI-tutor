"""Structured lesson and knowledge check schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.curriculum import DifficultyLevel, ImplementationStatus


class LessonSectionSchema(BaseModel):
    section_id: str
    kind: Literal[
        "what",
        "why",
        "problem_solved",
        "internals",
        "when_to_use",
        "complexity",
        "common_mistakes",
        "application",
    ]
    title: str
    content: str
    key_takeaways: list[str] = Field(default_factory=list)


class LessonExampleSchema(BaseModel):
    title: str
    input: dict[str, Any] = Field(default_factory=dict)
    walkthrough_steps: list[str] = Field(default_factory=list)
    output: str
    complexity_note: str = ""


class KnowledgeCheckSchema(BaseModel):
    check_id: str
    question: str
    question_type: Literal["mcq", "short_answer", "trace"]
    options: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str


class LessonDetail(BaseModel):
    lesson_id: str
    topic_id: str
    title: str
    summary: str
    difficulty: DifficultyLevel
    estimated_minutes: int
    order_index: int
    implementation_status: ImplementationStatus
    learning_objectives: list[str] = Field(default_factory=list)
    sections: list[LessonSectionSchema] = Field(default_factory=list)
    examples: list[LessonExampleSchema] = Field(default_factory=list)
    code_blocks: dict[str, str] = Field(default_factory=dict)
    knowledge_checks: list[KnowledgeCheckSchema] = Field(default_factory=list)


class LessonProgressResult(BaseModel):
    session_id: str
    lesson_id: str
    topic_id: str
    status: Literal["started", "completed"]
    lessons_started: list[str] = Field(default_factory=list)
    lessons_completed: list[str] = Field(default_factory=list)
    topic_progress_status: str
    updated_at: datetime
