"""Curriculum discovery service: categories, topics, prerequisites, learning paths."""

from __future__ import annotations

import math
from collections import defaultdict

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.models import (
    CategoryModel,
    LearningObjectiveModel,
    LessonModel,
    ProblemModel,
    TopicModel,
    TopicPrerequisiteModel,
)
from app.schemas.common import PaginationMeta
from app.schemas.curriculum import (
    CategorySummary,
    LearningPathNode,
    LearningPathResponse,
    LessonSummary,
    ProblemSummary,
    TopicCapabilities,
    TopicDetail,
    TopicPrerequisiteItem,
    TopicSummary,
)


class CurriculumService:
    """Queries seeded curriculum catalog, prerequisite DAGs, lessons, and problems."""

    def list_categories(self, db: Session) -> list[CategorySummary]:
        cats = db.scalars(select(CategoryModel).order_by(CategoryModel.order_index)).all()
        topics = db.scalars(select(TopicModel)).all()
        counts: dict[str, int] = defaultdict(int)
        impl_counts: dict[str, int] = defaultdict(int)
        for t in topics:
            counts[t.category_id] += 1
            if t.implementation_status in {"full", "guided"}:
                impl_counts[t.category_id] += 1

        return [
            CategorySummary(
                category_id=c.id,
                name=c.name,
                description=c.description,
                order_index=c.order_index,
                icon=c.icon,
                topic_count=counts[c.id],
                implemented_topic_count=impl_counts[c.id],
            )
            for c in cats
        ]

    def list_topics(
        self,
        db: Session,
        *,
        search: str | None = None,
        category: str | None = None,
        difficulty: str | None = None,
        implementation_status: str | None = None,
        featured_only: bool = False,
        sort_by: str = "recommended",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[TopicSummary], PaginationMeta]:
        stmt = select(TopicModel)
        if category:
            stmt = stmt.where(TopicModel.category_id == category)
        if difficulty:
            stmt = stmt.where(TopicModel.difficulty == difficulty.lower())
        if implementation_status:
            stmt = stmt.where(TopicModel.implementation_status == implementation_status.lower())
        if featured_only:
            stmt = stmt.where(TopicModel.is_featured.is_(True))
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    TopicModel.title.ilike(pattern),
                    TopicModel.summary.ilike(pattern),
                    TopicModel.id.ilike(pattern),
                )
            )

        all_rows = db.scalars(stmt).all()

        cat_names = {c.id: c.name for c in db.scalars(select(CategoryModel)).all()}
        cat_order = {c.id: c.order_index for c in db.scalars(select(CategoryModel)).all()}

        if sort_by == "title":
            all_rows.sort(key=lambda t: t.title.lower())
        elif sort_by == "difficulty":
            diff_rank = {"beginner": 0, "intermediate": 1, "advanced": 2}
            all_rows.sort(key=lambda t: (diff_rank.get(t.difficulty, 9), t.title))
        elif sort_by == "curriculum":
            all_rows.sort(key=lambda t: (cat_order.get(t.category_id, 99), t.order_index))
        else:
            # Recommended: featured Binary Search first, then full, guided, catalog_only
            status_rank = {"full": 0, "guided": 1, "catalog_only": 2}
            all_rows.sort(
                key=lambda t: (
                    0 if t.is_featured else 1,
                    t.featured_rank if t.featured_rank is not None else 999,
                    status_rank.get(t.implementation_status, 9),
                    cat_order.get(t.category_id, 99),
                    t.order_index,
                )
            )

        total_items = len(all_rows)
        total_pages = math.ceil(total_items / page_size) if total_items else 0
        start = (page - 1) * page_size
        page_rows = all_rows[start : start + page_size]

        summaries = self._hydrate_summaries(db, page_rows, cat_names)
        pagination = PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )
        return summaries, pagination

    def get_topic(self, db: Session, topic_id: str) -> TopicDetail:
        topic = db.get(TopicModel, topic_id)
        if topic is None:
            raise NotFoundError("Topic", topic_id)

        cat_names = {c.id: c.name for c in db.scalars(select(CategoryModel)).all()}
        summary = self._hydrate_summaries(db, [topic], cat_names)[0]
        prereqs = self.get_prerequisites(db, topic_id)

        next_rows = db.scalars(
            select(TopicPrerequisiteModel).where(
                TopicPrerequisiteModel.prerequisite_topic_id == topic_id
            )
        ).all()
        next_ids = [r.topic_id for r in next_rows]

        return TopicDetail(
            **summary.model_dump(),
            prerequisites=prereqs,
            recommended_next_topic_ids=next_ids,
        )

    def get_prerequisites(self, db: Session, topic_id: str) -> list[TopicPrerequisiteItem]:
        topic = db.get(TopicModel, topic_id)
        if topic is None:
            raise NotFoundError("Topic", topic_id)

        edges = db.scalars(
            select(TopicPrerequisiteModel).where(TopicPrerequisiteModel.topic_id == topic_id)
        ).all()
        items: list[TopicPrerequisiteItem] = []
        for edge in edges:
            pt = db.get(TopicModel, edge.prerequisite_topic_id)
            if pt is not None:
                items.append(
                    TopicPrerequisiteItem(
                        topic_id=pt.id,
                        title=pt.title,
                        category_id=pt.category_id,
                        difficulty=pt.difficulty,  # type: ignore[arg-type]
                        implementation_status=pt.implementation_status,  # type: ignore[arg-type]
                        strength=edge.strength,  # type: ignore[arg-type]
                    )
                )
        return items

    def get_learning_path(self, db: Session, topic_id: str) -> LearningPathResponse:
        target = db.get(TopicModel, topic_id)
        if target is None:
            raise NotFoundError("Topic", topic_id)

        edges = db.scalars(select(TopicPrerequisiteModel)).all()
        prereq_map: dict[str, list[str]] = defaultdict(list)
        next_map: dict[str, list[str]] = defaultdict(list)
        for e in edges:
            prereq_map[e.topic_id].append(e.prerequisite_topic_id)
            next_map[e.prerequisite_topic_id].append(e.topic_id)

        ordered_prereqs: list[str] = []
        visited: set[str] = set()

        def _dfs(tid: str) -> None:
            if tid in visited:
                return
            visited.add(tid)
            for p in prereq_map.get(tid, []):
                _dfs(p)
            if tid != topic_id:
                ordered_prereqs.append(tid)

        _dfs(topic_id)

        nodes: list[LearningPathNode] = []
        step = 1
        for pid in ordered_prereqs:
            pt = db.get(TopicModel, pid)
            if pt:
                nodes.append(
                    LearningPathNode(
                        step_order=step,
                        topic_id=pt.id,
                        title=pt.title,
                        category_id=pt.category_id,
                        difficulty=pt.difficulty,  # type: ignore[arg-type]
                        implementation_status=pt.implementation_status,  # type: ignore[arg-type]
                        is_target=False,
                        relation="prerequisite",
                    )
                )
                step += 1

        nodes.append(
            LearningPathNode(
                step_order=step,
                topic_id=target.id,
                title=target.title,
                category_id=target.category_id,
                difficulty=target.difficulty,  # type: ignore[arg-type]
                implementation_status=target.implementation_status,  # type: ignore[arg-type]
                is_target=True,
                relation="target",
            )
        )
        step += 1

        for nid in next_map.get(topic_id, [])[:4]:
            nt = db.get(TopicModel, nid)
            if nt:
                nodes.append(
                    LearningPathNode(
                        step_order=step,
                        topic_id=nt.id,
                        title=nt.title,
                        category_id=nt.category_id,
                        difficulty=nt.difficulty,  # type: ignore[arg-type]
                        implementation_status=nt.implementation_status,  # type: ignore[arg-type]
                        is_target=False,
                        relation="next_step",
                    )
                )
                step += 1

        return LearningPathResponse(target_topic_id=topic_id, nodes=nodes)

    def get_topic_lessons(self, db: Session, topic_id: str) -> list[LessonSummary]:
        if db.get(TopicModel, topic_id) is None:
            raise NotFoundError("Topic", topic_id)
        rows = db.scalars(
            select(LessonModel)
            .where(LessonModel.topic_id == topic_id)
            .order_by(LessonModel.order_index)
        ).all()
        return [
            LessonSummary(
                lesson_id=r.id,
                topic_id=r.topic_id,
                title=r.title,
                summary=r.summary,
                difficulty=r.difficulty,  # type: ignore[arg-type]
                estimated_minutes=r.estimated_minutes,
                order_index=r.order_index,
                implementation_status=r.implementation_status,  # type: ignore[arg-type]
                learning_objectives=list(r.learning_objectives or []),
            )
            for r in rows
        ]

    def get_topic_problems(self, db: Session, topic_id: str) -> list[ProblemSummary]:
        if db.get(TopicModel, topic_id) is None:
            raise NotFoundError("Topic", topic_id)
        rows = db.scalars(
            select(ProblemModel).where(ProblemModel.topic_id == topic_id)
        ).all()
        return [
            ProblemSummary(
                problem_id=r.id,
                topic_id=r.topic_id,
                title=r.title,
                difficulty=r.difficulty,  # type: ignore[arg-type]
                supported_languages=list(r.supported_languages or []),
                tags=list(r.tags or []),
            )
            for r in rows
        ]

    def _hydrate_summaries(
        self,
        db: Session,
        topics: list[TopicModel],
        cat_names: dict[str, str],
    ) -> list[TopicSummary]:
        if not topics:
            return []
        tids = [t.id for t in topics]

        prereq_rows = db.scalars(
            select(TopicPrerequisiteModel).where(TopicPrerequisiteModel.topic_id.in_(tids))
        ).all()
        prereqs_by_topic: dict[str, list[str]] = defaultdict(list)
        for pr in prereq_rows:
            prereqs_by_topic[pr.topic_id].append(pr.prerequisite_topic_id)

        obj_rows = db.scalars(
            select(LearningObjectiveModel)
            .where(LearningObjectiveModel.topic_id.in_(tids))
            .order_by(LearningObjectiveModel.order_index)
        ).all()
        objs_by_topic: dict[str, list[str]] = defaultdict(list)
        for obj in obj_rows:
            objs_by_topic[obj.topic_id].append(obj.objective_text)

        lesson_counts = dict(
            db.execute(
                select(LessonModel.topic_id, func.count(LessonModel.id))
                .where(LessonModel.topic_id.in_(tids))
                .group_by(LessonModel.topic_id)
            ).all()
        )
        problem_counts = dict(
            db.execute(
                select(ProblemModel.topic_id, func.count(ProblemModel.id))
                .where(ProblemModel.topic_id.in_(tids))
                .group_by(ProblemModel.topic_id)
            ).all()
        )

        out: list[TopicSummary] = []
        for t in topics:
            out.append(
                TopicSummary(
                    topic_id=t.id,
                    category_id=t.category_id,
                    category_name=cat_names.get(t.category_id, t.category_id),
                    title=t.title,
                    slug=t.slug,
                    summary=t.summary,
                    difficulty=t.difficulty,  # type: ignore[arg-type]
                    implementation_status=t.implementation_status,  # type: ignore[arg-type]
                    is_featured=t.is_featured,
                    featured_rank=t.featured_rank,
                    capabilities=TopicCapabilities.model_validate(t.capabilities or {}),
                    complexity_time=t.complexity_time,
                    complexity_space=t.complexity_space,
                    estimated_minutes=t.estimated_minutes,
                    tags=list(t.tags or []),
                    prerequisite_ids=prereqs_by_topic.get(t.id, []),
                    learning_objectives=objs_by_topic.get(t.id, []),
                    lesson_count=int(lesson_counts.get(t.id, 0)),
                    problem_count=int(problem_counts.get(t.id, 0)),
                )
            )
        return out
