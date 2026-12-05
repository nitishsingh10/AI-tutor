"""Idempotent database seed loader for categories, topics, prerequisites, lessons, and problems."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.curriculum.catalog_data import CATEGORIES, TOPICS
from app.curriculum.lessons_data import build_all_lessons
from app.curriculum.problems_data import ALL_PROBLEMS
from app.db.models import (
    CategoryModel,
    LearningObjectiveModel,
    LessonModel,
    ProblemModel,
    TestCaseModel,
    TopicModel,
    TopicPrerequisiteModel,
)
from app.db.session import create_db_engine, create_session_factory, init_db_schema

logger = logging.getLogger(__name__)


def seed_database(db: Session) -> dict[str, int]:
    """Upsert curriculum categories, topics, prerequisites, objectives, lessons, and problems."""
    stats = {
        "categories": 0,
        "topics": 0,
        "prerequisites": 0,
        "lessons": 0,
        "problems": 0,
        "test_cases": 0,
    }

    for cat in CATEGORIES:
        existing_cat = db.get(CategoryModel, cat.category_id)
        if existing_cat is None:
            db.add(
                CategoryModel(
                    id=cat.category_id,
                    name=cat.name,
                    description=cat.description,
                    order_index=cat.order_index,
                    icon=cat.icon,
                )
            )
        else:
            existing_cat.name = cat.name
            existing_cat.description = cat.description
            existing_cat.order_index = cat.order_index
            existing_cat.icon = cat.icon
        stats["categories"] += 1

    db.flush()

    for topic in TOPICS:
        existing_topic = db.get(TopicModel, topic.topic_id)
        caps = topic.capabilities_dict()
        if existing_topic is None:
            db.add(
                TopicModel(
                    id=topic.topic_id,
                    category_id=topic.category_id,
                    title=topic.title,
                    slug=topic.topic_id,
                    summary=topic.summary,
                    difficulty=topic.difficulty,
                    implementation_status=topic.implementation_status,
                    is_featured=topic.is_featured,
                    featured_rank=topic.featured_rank,
                    capabilities=caps,
                    complexity_time=topic.complexity_time,
                    complexity_space=topic.complexity_space,
                    estimated_minutes=topic.estimated_minutes,
                    tags=list(topic.tags),
                    order_index=topic.order_index,
                )
            )
        else:
            existing_topic.category_id = topic.category_id
            existing_topic.title = topic.title
            existing_topic.summary = topic.summary
            existing_topic.difficulty = topic.difficulty
            existing_topic.implementation_status = topic.implementation_status
            existing_topic.is_featured = topic.is_featured
            existing_topic.featured_rank = topic.featured_rank
            existing_topic.capabilities = caps
            existing_topic.complexity_time = topic.complexity_time
            existing_topic.complexity_space = topic.complexity_space
            existing_topic.estimated_minutes = topic.estimated_minutes
            existing_topic.tags = list(topic.tags)
            existing_topic.order_index = topic.order_index
        stats["topics"] += 1

    db.flush()

    # Sync prerequisites and learning objectives cleanly
    for topic in TOPICS:
        existing_prereqs = db.scalars(
            select(TopicPrerequisiteModel).where(TopicPrerequisiteModel.topic_id == topic.topic_id)
        ).all()
        existing_map = {p.prerequisite_topic_id: p for p in existing_prereqs}
        desired = [(pid, "required") for pid in topic.prerequisites] + [
            (pid, "recommended") for pid in topic.recommended_prerequisites
        ]
        desired_ids = {pid for pid, _ in desired}
        for pid, row in existing_map.items():
            if pid not in desired_ids:
                db.delete(row)
        for pid, strength in desired:
            if pid in existing_map:
                existing_map[pid].strength = strength
            else:
                db.add(
                    TopicPrerequisiteModel(
                        topic_id=topic.topic_id,
                        prerequisite_topic_id=pid,
                        strength=strength,
                    )
                )
            stats["prerequisites"] += 1

        existing_objs = db.scalars(
            select(LearningObjectiveModel).where(LearningObjectiveModel.topic_id == topic.topic_id)
        ).all()
        if [o.objective_text for o in sorted(existing_objs, key=lambda x: x.order_index)] != list(
            topic.objectives
        ):
            for o in existing_objs:
                db.delete(o)
            for idx, obj_text in enumerate(topic.objectives):
                db.add(
                    LearningObjectiveModel(
                        topic_id=topic.topic_id,
                        objective_text=obj_text,
                        order_index=idx,
                    )
                )

    for lesson_dict in build_all_lessons():
        existing_lesson = db.get(LessonModel, lesson_dict["id"])
        if existing_lesson is None:
            db.add(LessonModel(**lesson_dict))
        else:
            for k, v in lesson_dict.items():
                if k != "id":
                    setattr(existing_lesson, k, v)
        stats["lessons"] += 1

    db.flush()

    for prob in ALL_PROBLEMS:
        t_cases = prob["test_cases"]
        prob_fields = {k: v for k, v in prob.items() if k != "test_cases"}
        existing_prob = db.get(ProblemModel, prob["id"])
        if existing_prob is None:
            db.add(ProblemModel(**prob_fields))
        else:
            for k, v in prob_fields.items():
                if k != "id":
                    setattr(existing_prob, k, v)
        stats["problems"] += 1

        existing_cases = db.scalars(
            select(TestCaseModel).where(TestCaseModel.problem_id == prob["id"])
        ).all()
        if len(existing_cases) != len(t_cases):
            for c in existing_cases:
                db.delete(c)
            db.flush()
            for tc in t_cases:
                db.add(TestCaseModel(problem_id=prob["id"], **tc))
        stats["test_cases"] += len(t_cases)

    db.commit()
    return stats


def main() -> None:
    settings = Settings()
    engine = create_db_engine(settings.database_url)
    init_db_schema(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as db:
        stats = seed_database(db)
    print(f"Seeded database successfully: {stats}")


if __name__ == "__main__":
    main()
