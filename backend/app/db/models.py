"""SQLAlchemy ORM models for the AI Tutor DSA learning platform.

Domain persistence models are strictly separated from public Pydantic API schemas.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class UTCDateTime(TypeDecorator[datetime]):
    """Ensures datetimes loaded from SQLite or PostgreSQL always carry UTC tzinfo."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


def utcnow() -> datetime:
    return datetime.now(UTC)


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str] = mapped_column(String(120), default="Learner")
    is_guest: Mapped[bool] = mapped_column(Boolean, default=False)
    preferred_language: Mapped[str] = mapped_column(String(32), default="python")
    learner_level: Mapped[str] = mapped_column(String(32), default="beginner")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class AuthTokenModel(Base):
    __tablename__ = "auth_tokens"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime())
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class CategoryModel(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    icon: Mapped[str] = mapped_column(String(64), default="book")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    topics: Mapped[list[TopicModel]] = relationship(back_populates="category")


class TopicModel(Base):
    __tablename__ = "topics"

    id: Mapped[str] = mapped_column(String(96), primary_key=True)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    slug: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner", index=True)
    implementation_status: Mapped[str] = mapped_column(String(32), default="catalog_only", index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    featured_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    capabilities: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    complexity_time: Mapped[str] = mapped_column(String(120), default="")
    complexity_space: Mapped[str] = mapped_column(String(120), default="")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    category: Mapped[CategoryModel] = relationship(back_populates="topics")
    objectives: Mapped[list[LearningObjectiveModel]] = relationship(
        back_populates="topic", order_by="LearningObjectiveModel.order_index"
    )


class TopicPrerequisiteModel(Base):
    __tablename__ = "topic_prerequisites"
    __table_args__ = (
        UniqueConstraint("topic_id", "prerequisite_topic_id", name="uq_topic_prereq"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    prerequisite_topic_id: Mapped[str] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), index=True
    )
    strength: Mapped[str] = mapped_column(String(32), default="required")


class LearningObjectiveModel(Base):
    __tablename__ = "learning_objectives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    objective_text: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    topic: Mapped[TopicModel] = relationship(back_populates="objectives")


class LessonModel(Base):
    __tablename__ = "lessons"

    id: Mapped[str] = mapped_column(String(96), primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner")
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, default=list)
    sections: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    examples: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    code_blocks: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    knowledge_checks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    implementation_status: Mapped[str] = mapped_column(String(32), default="full")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class ProblemModel(Base):
    __tablename__ = "problems"

    id: Mapped[str] = mapped_column(String(96), primary_key=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="easy", index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    constraints: Mapped[list[str]] = mapped_column(JSON, default=list)
    examples: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    hints: Mapped[list[str]] = mapped_column(JSON, default=list)
    starter_code: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    expected_output_format: Mapped[str] = mapped_column(Text, default="")
    supported_languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    function_name: Mapped[str] = mapped_column(String(64), default="solve")
    evaluation_strategy: Mapped[str] = mapped_column(String(32), default="function_return")
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    reference_solution: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    test_cases: Mapped[list[TestCaseModel]] = relationship(
        back_populates="problem", order_by="TestCaseModel.order_index"
    )


class TestCaseModel(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), index=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    input_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    stdin_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_output: Mapped[Any] = mapped_column(JSON, nullable=True)
    expected_stdout: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    problem: Mapped[ProblemModel] = relationship(back_populates="test_cases")


class SessionModel(Base):
    __tablename__ = "learning_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[str | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    custom_topic: Mapped[str | None] = mapped_column(String(160), nullable=True)
    custom_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(32), default="python")
    learner_level: Mapped[str] = mapped_column(String(32), default="beginner")
    current_lesson_id: Mapped[str | None] = mapped_column(String(96), nullable=True)
    learning_mode: Mapped[str] = mapped_column(String(32), default="teaching")
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    turns_used: Mapped[int] = mapped_column(Integer, default=0)
    hints_used: Mapped[int] = mapped_column(Integer, default=0)
    lessons_started: Mapped[list[str]] = mapped_column(JSON, default=list)
    lessons_completed: Mapped[list[str]] = mapped_column(JSON, default=list)
    active_simulation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    simulator_state: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    misconceptions_observed: Mapped[list[str]] = mapped_column(JSON, default=list)
    progress_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)


class MessageModel(Base):
    __tablename__ = "session_messages"
    __table_args__ = (
        Index("ix_session_messages_session_created", "session_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("learning_sessions.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(String(32), default="teaching")
    pedagogical_intent: Mapped[str] = mapped_column(String(32), default="explain")
    code_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    identified_concepts: Mapped[list[str]] = mapped_column(JSON, default=list)
    misconceptions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    suggested_actions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    references: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    is_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback_notice: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class SimulationModel(Base):
    __tablename__ = "simulations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[str | None] = mapped_column(
        ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[str] = mapped_column(String(96), index=True)
    algorithm_id: Mapped[str] = mapped_column(String(96), index=True)
    viz_type: Mapped[str] = mapped_column(String(64), default="array_pointers")
    input_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    initial_state: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    total_steps: Mapped[int] = mapped_column(Integer, default=0)
    completion_status: Mapped[str] = mapped_column(String(32), default="ready")
    complexity_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class SubmissionModel(Base):
    __tablename__ = "submissions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str | None] = mapped_column(
        ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    passed_count: Mapped[int] = mapped_column(Integer, default=0)
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    hidden_passed_count: Mapped[int] = mapped_column(Integer, default=0)
    hidden_total_count: Mapped[int] = mapped_column(Integer, default=0)
    public_results: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    execution_time_ms: Mapped[int] = mapped_column(Integer, default=0)
    stdout: Mapped[str] = mapped_column(Text, default="")
    stderr: Mapped[str] = mapped_column(Text, default="")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    hint_cache: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation_cache: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class AssessmentModel(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str | None] = mapped_column(
        ForeignKey("learning_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[str] = mapped_column(String(96), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner")
    status: Mapped[str] = mapped_column(String(32), default="in_progress")
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    answer_key: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    understanding_level: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)


class AssessmentAnswerModel(Base):
    __tablename__ = "assessment_answers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[str] = mapped_column(String(64), nullable=False)
    user_answer: Mapped[str] = mapped_column(Text, default="")
    selected_option: Mapped[str | None] = mapped_column(String(255), nullable=True)
    code_submission: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=1.0)
    feedback: Mapped[str] = mapped_column(Text, default="")
    misconceptions_detected: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    rubric_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    deterministic_checks: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    evaluated_by: Mapped[str] = mapped_column(String(32), default="deterministic")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class TopicProgressModel(Base):
    __tablename__ = "topic_progress"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_user_topic_progress"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="not_started")
    lessons_started: Mapped[list[str]] = mapped_column(JSON, default=list)
    lessons_completed: Mapped[list[str]] = mapped_column(JSON, default=list)
    sessions_count: Mapped[int] = mapped_column(Integer, default=0)
    messages_count: Mapped[int] = mapped_column(Integer, default=0)
    simulations_count: Mapped[int] = mapped_column(Integer, default=0)
    problems_attempted: Mapped[int] = mapped_column(Integer, default=0)
    problems_solved: Mapped[int] = mapped_column(Integer, default=0)
    assessments_completed: Mapped[int] = mapped_column(Integer, default=0)
    average_assessment_score: Mapped[float] = mapped_column(Float, default=0.0)
    best_assessment_score: Mapped[float] = mapped_column(Float, default=0.0)
    hints_requested: Mapped[int] = mapped_column(Integer, default=0)
    misconception_counts: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    needs_revision: Mapped[bool] = mapped_column(Boolean, default=False)
    last_activity_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class MasteryRecordModel(Base):
    __tablename__ = "mastery_records"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_user_topic_mastery"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[str] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    mastery_level: Mapped[str] = mapped_column(String(32), default="not_started")
    mastery_score: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    verified_criteria: Mapped[list[str]] = mapped_column(JSON, default=list)
    missing_criteria: Mapped[list[str]] = mapped_column(JSON, default=list)
    achieved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class LearningEventModel(Base):
    __tablename__ = "learning_events"
    __table_args__ = (Index("ix_learning_events_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[str | None] = mapped_column(String(96), nullable=True, index=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
