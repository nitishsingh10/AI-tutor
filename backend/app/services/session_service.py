"""Persistent learning session CRUD, ownership enforcement, and lifecycle service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequestError, ForbiddenError, NotFoundError
from app.db.models import LessonModel, MessageModel, SessionModel, TopicModel
from app.schemas.session import (
    CreateSessionV1Request,
    LearnerLevel,
    LearningMode,
    SessionResponse,
    SessionStatus,
    UpdateSessionV1Request,
)
from app.services.progress_service import ProgressService


class SessionService:
    """Manages persistent learner sessions with strict user ownership enforcement."""

    def __init__(self, progress_service: ProgressService) -> None:
        self._progress = progress_service

    def create_session(
        self,
        db: Session,
        *,
        user_id: str,
        req: CreateSessionV1Request,
    ) -> SessionResponse:
        topic: TopicModel | None = None
        topic_id: str | None = None
        if req.custom_question and req.custom_question.strip():
            topic_title = (req.custom_topic or "").strip() or "Custom DSA Problem"
            if req.topic_id and db.get(TopicModel, req.topic_id):
                topic = db.get(TopicModel, req.topic_id)
                topic_id = topic.id if topic else None
        else:
            target_id = req.topic_id or "binary_search"
            topic = db.get(TopicModel, target_id)
            if topic is None:
                raise NotFoundError("Topic", target_id)
            topic_id = topic.id
            topic_title = topic.title

        lesson_id = req.current_lesson_id
        if lesson_id:
            lesson = db.get(LessonModel, lesson_id)
            if lesson is None:
                raise NotFoundError("Lesson", lesson_id)
        elif topic_id:
            default_lesson = db.scalar(
                select(LessonModel)
                .where(LessonModel.topic_id == topic_id)
                .order_by(LessonModel.order_index)
            )
            if default_lesson is not None:
                lesson_id = default_lesson.id

        session = SessionModel(
            id=f"sess_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            topic_id=topic_id,
            custom_topic=req.custom_topic.strip() if req.custom_topic else None,
            custom_question=req.custom_question.strip() if req.custom_question else None,
            language=req.language,
            learner_level=req.learner_level.value,
            current_lesson_id=lesson_id,
            learning_mode=req.learning_mode.value,
            status=SessionStatus.ACTIVE.value,
            progress_snapshot={"lessons_completed": 0, "assessments_taken": 0},
        )
        db.add(session)
        db.flush()

        # Seed initial welcoming tutor prompt inside the conversation history
        welcome = self._build_welcome_message(topic=topic, req=req, lesson_id=lesson_id)
        db.add(
            MessageModel(
                id=f"msg_{uuid.uuid4().hex[:12]}",
                session_id=session.id,
                role="tutor",
                content=welcome,
                mode=req.learning_mode.value,
                pedagogical_intent="explain",
                identified_concepts=[topic_title],
                suggested_actions=[
                    {"action_type": "open_lesson", "label": "Read Lesson Guide", "target_id": lesson_id, "payload": {}}
                    if lesson_id
                    else {"action_type": "request_hint", "label": "Ask a Question", "target_id": None, "payload": {}},
                ],
                references={
                    "topic_id": topic_id,
                    "lesson_ids": [lesson_id] if lesson_id else [],
                    "problem_ids": [],
                    "simulation_algorithm_id": topic_id if (topic and (topic.capabilities or {}).get("simulator")) else None,
                },
            )
        )

        if topic_id:
            prog = self._progress.get_or_create_topic_progress(
                db, user_id=user_id, topic_id=topic_id
            )
            prog.sessions_count += 1
            self._progress.record_event(
                db,
                user_id=user_id,
                topic_id=topic_id,
                session_id=session.id,
                event_type="session_started",
                event_data={"mode": req.learning_mode.value, "language": req.language},
            )
            self._progress.recompute_mastery(db, user_id=user_id, topic_id=topic_id)

        db.commit()
        db.refresh(session)
        return self.to_response(db, session)

    def list_sessions(
        self,
        db: Session,
        *,
        user_id: str,
        topic_id: str | None = None,
        status_filter: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[SessionResponse], int]:
        stmt = select(SessionModel).where(SessionModel.user_id == user_id)
        count_stmt = select(func.count(SessionModel.id)).where(SessionModel.user_id == user_id)
        if topic_id:
            stmt = stmt.where(SessionModel.topic_id == topic_id)
            count_stmt = count_stmt.where(SessionModel.topic_id == topic_id)
        if status_filter:
            stmt = stmt.where(SessionModel.status == status_filter)
            count_stmt = count_stmt.where(SessionModel.status == status_filter)

        total = int(db.scalar(count_stmt) or 0)
        rows = db.scalars(
            stmt.order_by(desc(SessionModel.updated_at)).offset(offset).limit(limit)
        ).all()
        return [self.to_response(db, row) for row in rows], total

    def get_session(self, db: Session, *, user_id: str, session_id: str) -> SessionResponse:
        session = self.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        return self.to_response(db, session)

    def update_session(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
        req: UpdateSessionV1Request,
    ) -> SessionResponse:
        session = self.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        if req.language is not None:
            session.language = req.language
        if req.learner_level is not None:
            session.learner_level = req.learner_level.value
        if req.learning_mode is not None:
            session.learning_mode = req.learning_mode.value
        if req.current_lesson_id is not None:
            if db.get(LessonModel, req.current_lesson_id) is None:
                raise NotFoundError("Lesson", req.current_lesson_id)
            session.current_lesson_id = req.current_lesson_id
        session.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(session)
        return self.to_response(db, session)

    def delete_session(self, db: Session, *, user_id: str, session_id: str) -> dict[str, str]:
        session = self.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        db.delete(session)
        db.commit()
        return {"deleted_session_id": session_id}

    def reset_session(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
    ) -> SessionResponse:
        """Reset an AI tutoring run back to Turn 0 of 3 while preserving the workspace topic."""
        session = self.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        now = datetime.now(UTC)
        session.status = SessionStatus.ACTIVE.value
        session.turns_used = 0
        session.hints_used = 0
        session.completed_at = None
        session.summary = None
        session.updated_at = now

        # Clear prior run conversation messages and re-seed fresh welcome message
        prior_msgs = db.scalars(
            select(MessageModel).where(MessageModel.session_id == session_id)
        ).all()
        for row in prior_msgs:
            db.delete(row)
        db.flush()

        topic = db.get(TopicModel, session.topic_id) if session.topic_id else None
        topic_title = (
            topic.title
            if topic is not None
            else (session.custom_topic or "Custom DSA Problem")
        )
        req_stub = CreateSessionV1Request(
            topic_id=session.topic_id,
            custom_topic=session.custom_topic,
            custom_question=session.custom_question,
            language=session.language,  # type: ignore[arg-type]
            learner_level=LearnerLevel(session.learner_level),
            learning_mode=LearningMode(session.learning_mode),
            current_lesson_id=session.current_lesson_id,
        )
        welcome = self._build_welcome_message(
            topic=topic, req=req_stub, lesson_id=session.current_lesson_id
        )
        db.add(
            MessageModel(
                id=f"msg_{uuid.uuid4().hex[:12]}",
                session_id=session.id,
                role="tutor",
                content=welcome,
                mode=session.learning_mode,
                pedagogical_intent="explain",
                identified_concepts=[topic_title],
                suggested_actions=[],
                references={
                    "topic_id": session.topic_id,
                    "lesson_ids": [session.current_lesson_id] if session.current_lesson_id else [],
                    "problem_ids": [],
                    "simulation_algorithm_id": session.topic_id if (topic and (topic.capabilities or {}).get("simulator")) else None,
                },
            )
        )
        db.commit()
        db.refresh(session)
        return self.to_response(db, session)

    def complete_session(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
    ) -> SessionResponse:
        session = self.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        if session.status == SessionStatus.COMPLETED.value:
            return self.to_response(db, session)

        now = datetime.now(UTC)
        session.status = SessionStatus.COMPLETED.value
        session.completed_at = now
        session.updated_at = now

        msg_count = int(
            db.scalar(
                select(func.count(MessageModel.id)).where(MessageModel.session_id == session_id)
            )
            or 0
        )
        session.summary = {
            "turns_used": session.turns_used,
            "hints_used": session.hints_used,
            "message_count": msg_count,
            "lessons_completed": list(session.lessons_completed or []),
            "misconceptions_observed": list(session.misconceptions_observed or []),
            "next_step": "Review weak checkpoints or attempt a practice coding submission.",
        }

        if session.topic_id:
            self._progress.record_event(
                db,
                user_id=user_id,
                topic_id=session.topic_id,
                session_id=session_id,
                event_type="session_completed",
                event_data=session.summary,
            )
            self._progress.recompute_mastery(db, user_id=user_id, topic_id=session.topic_id)

        db.commit()
        db.refresh(session)
        return self.to_response(db, session)

    def get_owned_session_model(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
    ) -> SessionModel:
        if not session_id.strip():
            raise BadRequestError("session_id cannot be empty.")
        session = db.get(SessionModel, session_id)
        if session is None:
            raise NotFoundError("Session", session_id)
        if session.user_id != user_id:
            raise ForbiddenError("You do not have access to another user's learning session.")
        return session

    def to_response(self, db: Session, session: SessionModel) -> SessionResponse:
        topic = db.get(TopicModel, session.topic_id) if session.topic_id else None
        topic_title = (
            topic.title
            if topic is not None
            else (session.custom_topic or "Custom DSA Problem")
        )
        msg_count = int(
            db.scalar(
                select(func.count(MessageModel.id)).where(MessageModel.session_id == session.id)
            )
            or 0
        )
        return SessionResponse(
            session_id=session.id,
            user_id=session.user_id,
            topic_id=session.topic_id,
            topic_title=topic_title,
            custom_topic=session.custom_topic,
            custom_question=session.custom_question,
            language=session.language,
            learner_level=LearnerLevel(session.learner_level),
            current_lesson_id=session.current_lesson_id,
            learning_mode=LearningMode(session.learning_mode),
            status=SessionStatus(session.status),
            turns_used=session.turns_used,
            max_turns=3,
            hints_used=session.hints_used,
            message_count=msg_count,
            lessons_started=list(session.lessons_started or []),
            lessons_completed=list(session.lessons_completed or []),
            active_simulation_id=session.active_simulation_id,
            simulator_state=session.simulator_state,
            misconceptions_observed=list(session.misconceptions_observed or []),
            progress_snapshot=dict(session.progress_snapshot or {}),
            summary=session.summary,
            created_at=session.created_at,
            updated_at=session.updated_at,
            completed_at=session.completed_at,
        )

    def _build_welcome_message(
        self,
        *,
        topic: TopicModel | None,
        req: CreateSessionV1Request,
        lesson_id: str | None,
    ) -> str:
        if req.custom_question:
            title = req.custom_topic or "your custom DSA problem"
            return (
                f"Welcome! We're working in **{req.learning_mode.value}** mode ({req.learner_level.value} level, "
                f"{req.language}) on **{title}**.\n\n"
                f"Problem: {req.custom_question}\n\n"
                "Share your initial approach, or ask me to explain the core idea first!"
            )
        assert topic is not None
        return (
            f"Welcome to **{topic.title}** ({req.learning_mode.value} mode · {req.learner_level.value} level · "
            f"{req.language})!\n\n"
            f"{topic.summary}\n\n"
            "What would you like to explore first—why this concept exists, a visual execution walkthrough, "
            "or trying a step-by-step trace?"
        )
