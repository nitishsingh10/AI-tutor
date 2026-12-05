"""System health and safe frontend configuration schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DependencyHealth(BaseModel):
    status: str  # ready | degraded | unavailable | disabled
    detail: str = ""


class HealthData(BaseModel):
    status: str  # ok | degraded
    version: str
    environment: str
    database: DependencyHealth
    ai_provider: dict[str, object]
    code_execution: DependencyHealth
    curriculum_topics_count: int


class ConfigData(BaseModel):
    api_version: str = "v1"
    supported_languages: list[str]
    learner_levels: list[str]
    learning_modes: list[str]
    featured_topic_id: str
    features: dict[str, bool] = Field(default_factory=dict)
    auth_modes: list[str]
    streaming_protocols: dict[str, bool]
    code_execution_mode: str
