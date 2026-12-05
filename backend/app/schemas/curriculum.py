"""Curriculum, category, topic, prerequisite, and learning path schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ImplementationStatus = Literal["full", "guided", "catalog_only"]
DifficultyLevel = Literal["beginner", "intermediate", "advanced"]


class TopicCapabilities(BaseModel):
    lesson: bool = False
    simulator: bool = False
    visualization: bool = False
    practice_problems: bool = False
    assessment: bool = False
    tutor: bool = True
    deterministic_verification: bool = False


class CategorySummary(BaseModel):
    category_id: str
    name: str
    description: str
    order_index: int
    icon: str
    topic_count: int
    implemented_topic_count: int


class TopicPrerequisiteItem(BaseModel):
    topic_id: str
    title: str
    category_id: str
    difficulty: DifficultyLevel
    implementation_status: ImplementationStatus
    strength: Literal["required", "recommended"] = "required"


class TopicSummary(BaseModel):
    topic_id: str
    category_id: str
    category_name: str
    title: str
    slug: str
    summary: str
    difficulty: DifficultyLevel
    implementation_status: ImplementationStatus
    is_featured: bool
    featured_rank: int | None = None
    capabilities: TopicCapabilities
    complexity_time: str
    complexity_space: str
    estimated_minutes: int
    tags: list[str] = Field(default_factory=list)
    prerequisite_ids: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    lesson_count: int = 0
    problem_count: int = 0


class TopicDetail(TopicSummary):
    prerequisites: list[TopicPrerequisiteItem] = Field(default_factory=list)
    recommended_next_topic_ids: list[str] = Field(default_factory=list)


class LearningPathNode(BaseModel):
    step_order: int
    topic_id: str
    title: str
    category_id: str
    difficulty: DifficultyLevel
    implementation_status: ImplementationStatus
    is_target: bool = False
    relation: Literal["prerequisite", "target", "next_step"]


class LearningPathResponse(BaseModel):
    target_topic_id: str
    nodes: list[LearningPathNode]


class LessonSummary(BaseModel):
    lesson_id: str
    topic_id: str
    title: str
    summary: str
    difficulty: DifficultyLevel
    estimated_minutes: int
    order_index: int
    implementation_status: ImplementationStatus
    learning_objectives: list[str] = Field(default_factory=list)


class ProblemSummary(BaseModel):
    problem_id: str
    topic_id: str
    title: str
    difficulty: Literal["easy", "medium", "hard"]
    supported_languages: list[str]
    tags: list[str] = Field(default_factory=list)
