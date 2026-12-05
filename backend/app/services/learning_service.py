"""Structured lesson retrieval and session lesson progression service."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.db.models import LessonModel, SessionModel
from app.schemas.lesson import (
    KnowledgeCheckSchema,
    LessonDetail,
    LessonExampleSchema,
    LessonProgressResult,
    LessonSectionSchema,
)
from app.services.progress_service import ProgressService


class LearningService:
    """Delivers structured lessons and tracks lesson start/completion."""

    def __init__(self, progress_service: ProgressService) -> None:
        self._progress = progress_service

    def get_lesson(self, db: Session, lesson_id: str) -> LessonDetail:
        lesson = db.get(LessonModel, lesson_id)
        if lesson is None:
            raise NotFoundError("Lesson", lesson_id)
        return LessonDetail(
            lesson_id=lesson.id,
            topic_id=lesson.topic_id,
            title=lesson.title,
            summary=lesson.summary,
            difficulty=lesson.difficulty,  # type: ignore[arg-type]
            estimated_minutes=lesson.estimated_minutes,
            order_index=lesson.order_index,
            implementation_status=lesson.implementation_status,  # type: ignore[arg-type]
            learning_objectives=list(lesson.learning_objectives or []),
            sections=[LessonSectionSchema.model_validate(s) for s in (lesson.sections or [])],
            examples=[LessonExampleSchema.model_validate(e) for e in (lesson.examples or [])],
            code_blocks=dict(lesson.code_blocks or {}),
            knowledge_checks=[
                KnowledgeCheckSchema.model_validate(k) for k in (lesson.knowledge_checks or [])
            ],
        )

    def start_lesson(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
        lesson_id: str,
    ) -> LessonProgressResult:
        session = self._get_owned_session(db, user_id, session_id)
        lesson = db.get(LessonModel, lesson_id)
        if lesson is None:
            raise NotFoundError("Lesson", lesson_id)

        started = list(session.lessons_started or [])
        if lesson_id not in started:
            started.append(lesson_id)
        session.lessons_started = started
        session.current_lesson_id = lesson_id

        prog = self._progress.get_or_create_topic_progress(
            db, user_id=user_id, topic_id=lesson.topic_id
        )
        p_started = list(prog.lessons_started or [])
        if lesson_id not in p_started:
            p_started.append(lesson_id)
        prog.lessons_started = p_started
        self._progress.record_event(
            db,
            user_id=user_id,
            topic_id=lesson.topic_id,
            session_id=session_id,
            event_type="lesson_started",
            event_data={"lesson_id": lesson_id},
        )
        self._progress.recompute_mastery(db, user_id=user_id, topic_id=lesson.topic_id)
        db.commit()
        return LessonProgressResult(
            session_id=session_id,
            lesson_id=lesson_id,
            topic_id=lesson.topic_id,
            status="started",
            lessons_started=list(session.lessons_started or []),
            lessons_completed=list(session.lessons_completed or []),
            topic_progress_status=prog.status,
            updated_at=datetime.now(UTC),
        )

    def complete_lesson(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
        lesson_id: str,
    ) -> LessonProgressResult:
        session = self._get_owned_session(db, user_id, session_id)
        lesson = db.get(LessonModel, lesson_id)
        if lesson is None:
            raise NotFoundError("Lesson", lesson_id)

        started = list(session.lessons_started or [])
        if lesson_id not in started:
            started.append(lesson_id)
        completed = list(session.lessons_completed or [])
        if lesson_id not in completed:
            completed.append(lesson_id)
        session.lessons_started = started
        session.lessons_completed = completed

        prog = self._progress.get_or_create_topic_progress(
            db, user_id=user_id, topic_id=lesson.topic_id
        )
        p_started = list(prog.lessons_started or [])
        if lesson_id not in p_started:
            p_started.append(lesson_id)
        p_completed = list(prog.lessons_completed or [])
        if lesson_id not in p_completed:
            p_completed.append(lesson_id)
        prog.lessons_started = p_started
        prog.lessons_completed = p_completed

        self._progress.record_event(
            db,
            user_id=user_id,
            topic_id=lesson.topic_id,
            session_id=session_id,
            event_type="lesson_completed",
            event_data={"lesson_id": lesson_id},
        )
        # Note: strictly NEVER marks topic mastered on lesson completion alone!
        self._progress.recompute_mastery(db, user_id=user_id, topic_id=lesson.topic_id)
        db.commit()
        return LessonProgressResult(
            session_id=session_id,
            lesson_id=lesson_id,
            topic_id=lesson.topic_id,
            status="completed",
            lessons_started=list(session.lessons_started or []),
            lessons_completed=list(session.lessons_completed or []),
            topic_progress_status=prog.status,
            updated_at=datetime.now(UTC),
        )

    def _get_owned_session(self, db: Session, user_id: str, session_id: str) -> SessionModel:
        session = db.get(SessionModel, session_id)
        if session is None:
            raise NotFoundError("Session", session_id)
        if session.user_id != user_id:
            raise ForbiddenError("You do not have permission to modify this session.")
        return session
