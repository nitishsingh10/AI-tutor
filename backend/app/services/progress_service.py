"""Learner progress tracking, strict mastery calculation, history, and recommendation engine."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import (
    LearningEventModel,
    MasteryRecordModel,
    TopicModel,
    TopicPrerequisiteModel,
    TopicProgressModel,
)
from app.schemas.progress import (
    HistoryEventItem,
    MasteryLevel,
    MasteryOverviewResponse,
    MasteryRecordItem,
    ProgressSummaryResponse,
    RecommendationItem,
    TopicProgressItem,
    WeakTopicItem,
)


class ProgressService:
    """Persists learner events and enforces strict non-trivial mastery progression."""

    def record_event(
        self,
        db: Session,
        *,
        user_id: str,
        event_type: str,
        topic_id: str | None = None,
        session_id: str | None = None,
        event_data: dict[str, Any] | None = None,
    ) -> None:
        db.add(
            LearningEventModel(
                id=f"evt_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                topic_id=topic_id,
                session_id=session_id,
                event_type=event_type,
                event_data=event_data or {},
            )
        )

    def get_or_create_topic_progress(
        self,
        db: Session,
        *,
        user_id: str,
        topic_id: str,
    ) -> TopicProgressModel:
        row = db.scalar(
            select(TopicProgressModel).where(
                TopicProgressModel.user_id == user_id,
                TopicProgressModel.topic_id == topic_id,
            )
        )
        if row is None:
            row = TopicProgressModel(
                user_id=user_id,
                topic_id=topic_id,
                status="not_started",
                lessons_started=[],
                lessons_completed=[],
                misconception_counts={},
            )
            db.add(row)
            db.flush()
        return row

    def recompute_mastery(self, db: Session, *, user_id: str, topic_id: str) -> MasteryRecordModel:
        """Compute topic status & mastery strictly from multi-signal evidence.

        Opening a topic or completing a single lesson CANNOT mark a topic mastered.
        """
        topic = db.get(TopicModel, topic_id)
        prog = self.get_or_create_topic_progress(db, user_id=user_id, topic_id=topic_id)
        caps = (topic.capabilities if topic else {}) or {}

        has_lesson_cap = bool(caps.get("lesson", False))
        has_practice_cap = bool(caps.get("practice_problems", False))
        has_assess_cap = bool(caps.get("assessment", False))

        lessons_done = len(prog.lessons_completed or []) > 0
        assessments_done = prog.assessments_completed > 0
        best_score = float(prog.best_assessment_score or 0.0)
        avg_score = float(prog.average_assessment_score or 0.0)
        problems_solved = prog.problems_solved
        total_misconceptions = sum((prog.misconception_counts or {}).values())

        verified: list[str] = []
        missing: list[str] = []

        if has_lesson_cap:
            if lessons_done:
                verified.append("Completed structured topic lesson")
            else:
                missing.append("Complete structured topic lesson")

        if has_assess_cap:
            if assessments_done and best_score >= 0.80:
                verified.append(f"Scored {best_score:.2f} (>= 0.80) on assessment")
            else:
                missing.append("Achieve >= 0.80 score on topic assessment")

        if has_practice_cap:
            if problems_solved >= 1:
                verified.append(f"Solved {problems_solved} practice problem(s)")
            else:
                missing.append("Solve at least 1 practice coding problem")

        if prog.messages_count >= 1:
            verified.append("Engaged with Socratic tutor")

        # Determine mastery level & score
        score_components: list[float] = []
        if has_lesson_cap:
            score_components.append(0.25 if lessons_done else (0.1 if prog.lessons_started else 0.0))
        else:
            score_components.append(0.25 if prog.sessions_count > 0 else 0.0)

        if has_assess_cap:
            score_components.append(0.45 * min(1.0, best_score))
        else:
            score_components.append(0.25 if prog.messages_count >= 2 else 0.0)

        if has_practice_cap:
            score_components.append(0.30 if problems_solved >= 1 else (0.1 if prog.problems_attempted >= 1 else 0.0))
        else:
            score_components.append(0.20 if prog.messages_count >= 3 else 0.0)

        mastery_score = round(min(1.0, sum(score_components)), 3)

        # Strict mastery gate: requires actual assessment + practice (where supported) AND no failing accuracy
        can_master = (
            (not has_lesson_cap or lessons_done)
            and (not has_assess_cap or (assessments_done and best_score >= 0.80))
            and (not has_practice_cap or problems_solved >= 1)
            and (has_assess_cap or has_practice_cap)  # catalog-only topics cannot become "mastered" automatically
        )

        if can_master and avg_score >= 0.65:
            level: MasteryLevel = "mastered"
        elif (
            (assessments_done and best_score >= 0.70)
            or (problems_solved >= 1 and lessons_done)
        ):
            level = "proficient"
        elif prog.problems_attempted > 0 or assessments_done or prog.simulations_count > 0:
            level = "practicing"
        elif prog.sessions_count > 0 or prog.lessons_started or lessons_done or prog.messages_count > 0:
            level = "in_progress"
        else:
            level = "not_started"

        needs_revision = (
            (assessments_done and avg_score < 0.60)
            or total_misconceptions >= 2
            or (prog.problems_attempted >= 2 and prog.problems_solved == 0)
        )
        prog.status = level
        prog.needs_revision = needs_revision
        prog.last_activity_at = datetime.now(UTC)

        record = db.scalar(
            select(MasteryRecordModel).where(
                MasteryRecordModel.user_id == user_id,
                MasteryRecordModel.topic_id == topic_id,
            )
        )
        if record is None:
            record = MasteryRecordModel(
                user_id=user_id,
                topic_id=topic_id,
            )
            db.add(record)

        record.mastery_level = level
        record.mastery_score = mastery_score
        record.evidence_summary = {
            "lessons_completed": len(prog.lessons_completed or []),
            "assessments_completed": prog.assessments_completed,
            "best_assessment_score": best_score,
            "problems_solved": problems_solved,
            "misconceptions": total_misconceptions,
        }
        record.verified_criteria = verified
        record.missing_criteria = missing
        if level == "mastered" and record.achieved_at is None:
            record.achieved_at = datetime.now(UTC)
        elif level != "mastered":
            record.achieved_at = None

        return record

    def record_misconceptions(
        self,
        db: Session,
        *,
        user_id: str,
        topic_id: str | None,
        codes: list[str],
    ) -> None:
        if not topic_id or not codes:
            return
        if db.get(TopicModel, topic_id) is None:
            return
        prog = self.get_or_create_topic_progress(db, user_id=user_id, topic_id=topic_id)
        counts = dict(prog.misconception_counts or {})
        for c in codes:
            counts[c] = counts.get(c, 0) + 1
        prog.misconception_counts = counts
        self.recompute_mastery(db, user_id=user_id, topic_id=topic_id)

    def get_progress_summary(self, db: Session, user_id: str) -> ProgressSummaryResponse:
        rows = db.scalars(
            select(TopicProgressModel)
            .where(TopicProgressModel.user_id == user_id)
            .order_by(desc(TopicProgressModel.last_activity_at))
        ).all()
        topics_map = {t.id: t for t in db.scalars(select(TopicModel)).all()}
        items: list[TopicProgressItem] = []
        for r in rows:
            t = topics_map.get(r.topic_id)
            items.append(
                TopicProgressItem(
                    topic_id=r.topic_id,
                    topic_title=t.title if t else r.topic_id,
                    category_id=t.category_id if t else "unknown",
                    status=r.status,  # type: ignore[arg-type]
                    lessons_started_count=len(r.lessons_started or []),
                    lessons_completed_count=len(r.lessons_completed or []),
                    sessions_count=r.sessions_count,
                    messages_count=r.messages_count,
                    simulations_count=r.simulations_count,
                    problems_attempted=r.problems_attempted,
                    problems_solved=r.problems_solved,
                    assessments_completed=r.assessments_completed,
                    average_assessment_score=round(float(r.average_assessment_score or 0.0), 3),
                    best_assessment_score=round(float(r.best_assessment_score or 0.0), 3),
                    hints_requested=r.hints_requested,
                    misconception_counts=dict(r.misconception_counts or {}),
                    needs_revision=r.needs_revision,
                    last_activity_at=r.last_activity_at,
                )
            )
        return ProgressSummaryResponse(
            user_id=user_id,
            topics_started=len([i for i in items if i.status != "not_started"]),
            topics_mastered=len([i for i in items if i.status == "mastered"]),
            total_sessions=sum(i.sessions_count for i in items),
            total_problems_solved=sum(i.problems_solved for i in items),
            total_assessments_completed=sum(i.assessments_completed for i in items),
            topics=items,
        )

    def get_history(self, db: Session, user_id: str, *, limit: int = 50) -> list[HistoryEventItem]:
        rows = db.scalars(
            select(LearningEventModel)
            .where(LearningEventModel.user_id == user_id)
            .order_by(desc(LearningEventModel.created_at))
            .limit(limit)
        ).all()
        return [
            HistoryEventItem(
                event_id=r.id,
                event_type=r.event_type,
                topic_id=r.topic_id,
                session_id=r.session_id,
                event_data=dict(r.event_data or {}),
                created_at=r.created_at,
            )
            for r in rows
        ]

    def get_weak_topics(self, db: Session, user_id: str) -> list[WeakTopicItem]:
        rows = db.scalars(
            select(TopicProgressModel).where(TopicProgressModel.user_id == user_id)
        ).all()
        topics_map = {t.id: t for t in db.scalars(select(TopicModel)).all()}
        weak: list[WeakTopicItem] = []
        for r in rows:
            total_misc = sum((r.misconception_counts or {}).values())
            low_assess = r.assessments_completed > 0 and r.average_assessment_score < 0.7
            unsolved_practice = r.problems_attempted > 0 and r.problems_solved == 0
            if r.needs_revision or low_assess or total_misc > 0 or unsolved_practice:
                reasons: list[str] = []
                if low_assess:
                    reasons.append(f"Average assessment score {r.average_assessment_score:.0%}")
                if total_misc > 0:
                    reasons.append(f"Recorded {total_misc} misconception(s)")
                if unsolved_practice:
                    reasons.append("Attempted practice problem without passing yet")
                t = topics_map.get(r.topic_id)
                weak.append(
                    WeakTopicItem(
                        topic_id=r.topic_id,
                        title=t.title if t else r.topic_id,
                        category_id=t.category_id if t else "unknown",
                        average_assessment_score=round(float(r.average_assessment_score or 0.0), 3),
                        problems_attempted=r.problems_attempted,
                        problems_solved=r.problems_solved,
                        misconception_counts=dict(r.misconception_counts or {}),
                        reason="; ".join(reasons) or "Needs further practice and review",
                    )
                )
        return weak

    def get_mastery(self, db: Session, user_id: str) -> MasteryOverviewResponse:
        rows = db.scalars(
            select(MasteryRecordModel).where(MasteryRecordModel.user_id == user_id)
        ).all()
        topics_map = {t.id: t for t in db.scalars(select(TopicModel)).all()}
        records = [
            MasteryRecordItem(
                topic_id=r.topic_id,
                topic_title=topics_map[r.topic_id].title if r.topic_id in topics_map else r.topic_id,
                mastery_level=r.mastery_level,  # type: ignore[arg-type]
                mastery_score=r.mastery_score,
                verified_criteria=list(r.verified_criteria or []),
                missing_criteria=list(r.missing_criteria or []),
                achieved_at=r.achieved_at,
            )
            for r in rows
        ]
        return MasteryOverviewResponse(
            user_id=user_id,
            mastered_count=len([r for r in records if r.mastery_level == "mastered"]),
            proficient_count=len([r for r in records if r.mastery_level == "proficient"]),
            in_progress_count=len([r for r in records if r.mastery_level in {"in_progress", "practicing"}]),
            records=records,
        )

    def get_recommendations(self, db: Session, user_id: str, *, limit: int = 6) -> list[RecommendationItem]:
        progress_rows = db.scalars(
            select(TopicProgressModel).where(TopicProgressModel.user_id == user_id)
        ).all()
        prog_by_tid = {p.topic_id: p for p in progress_rows}
        all_topics = db.scalars(select(TopicModel)).all()
        topic_by_id = {t.id: t for t in all_topics}

        prereq_rows = db.scalars(select(TopicPrerequisiteModel)).all()
        prereqs_map: dict[str, list[str]] = {}
        for pr in prereq_rows:
            prereqs_map.setdefault(pr.topic_id, []).append(pr.prerequisite_topic_id)

        def _prereqs_ok(tid: str) -> bool:
            for pid in prereqs_map.get(tid, []):
                pp = prog_by_tid.get(pid)
                if pp is None or pp.status not in {"proficient", "mastered"}:
                    return False
            return True

        recs: list[RecommendationItem] = []
        seen: set[str] = set()
        priority = 1

        # 1. Binary Search is always top featured recommendation if not yet mastered/proficient
        bs = topic_by_id.get("binary_search")
        bs_prog = prog_by_tid.get("binary_search")
        if bs and (bs_prog is None or bs_prog.status in {"not_started", "in_progress"}):
            recs.append(
                RecommendationItem(
                    topic_id=bs.id,
                    title=bs.title,
                    category_id=bs.category_id,
                    difficulty=bs.difficulty,
                    reason="Featured priority topic with complete guided lesson, interactive simulator, practice problems, and deterministic verification.",
                    priority=priority,
                    action_type="start_featured",
                    prerequisites_satisfied=True,
                )
            )
            seen.add(bs.id)
            priority += 1

        # 2. Weak topics needing revision
        for wt in self.get_weak_topics(db, user_id):
            if wt.topic_id in seen or wt.topic_id not in topic_by_id:
                continue
            t = topic_by_id[wt.topic_id]
            recs.append(
                RecommendationItem(
                    topic_id=t.id,
                    title=t.title,
                    category_id=t.category_id,
                    difficulty=t.difficulty,
                    reason=f"Recommended revision: {wt.reason}.",
                    priority=priority,
                    action_type="revise_weak_topic",
                    prerequisites_satisfied=_prereqs_ok(t.id),
                )
            )
            seen.add(t.id)
            priority += 1

        # 3. Continue in-progress / practicing topics
        for tid, p in prog_by_tid.items():
            if tid in seen or tid not in topic_by_id:
                continue
            if p.status in {"in_progress", "practicing"}:
                t = topic_by_id[tid]
                recs.append(
                    RecommendationItem(
                        topic_id=t.id,
                        title=t.title,
                        category_id=t.category_id,
                        difficulty=t.difficulty,
                        reason="Continue active progress toward proficiency and mastery.",
                        priority=priority,
                        action_type="continue_progress",
                        prerequisites_satisfied=_prereqs_ok(t.id),
                    )
                )
                seen.add(t.id)
                priority += 1

        # 4. Next unlocked / full-featured topics
        candidates = sorted(
            all_topics,
            key=lambda t: (
                0 if t.is_featured else 1,
                t.featured_rank if t.featured_rank is not None else 999,
                0 if t.implementation_status == "full" else (1 if t.implementation_status == "guided" else 2),
                t.order_index,
            ),
        )
        for t in candidates:
            if len(recs) >= limit:
                break
            if t.id in seen:
                continue
            p = prog_by_tid.get(t.id)
            if p and p.status == "mastered":
                continue
            ok = _prereqs_ok(t.id)
            if ok or t.difficulty == "beginner":
                recs.append(
                    RecommendationItem(
                        topic_id=t.id,
                        title=t.title,
                        category_id=t.category_id,
                        difficulty=t.difficulty,
                        reason=(
                            "Prerequisites satisfied — ready to learn next."
                            if ok
                            else "Popular beginner-friendly core DSA topic."
                        ),
                        priority=priority,
                        action_type="learn_next_topic",
                        prerequisites_satisfied=ok,
                    )
                )
                seen.add(t.id)
                priority += 1

        return recs[:limit]
