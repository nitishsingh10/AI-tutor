"""Curriculum categories, topics, prerequisites, learning paths, lessons, and problems."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request

from app.api.deps import DbSession
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.curriculum import (
    CategorySummary,
    LearningPathResponse,
    LessonSummary,
    ProblemSummary,
    TopicDetail,
    TopicPrerequisiteItem,
    TopicSummary,
)

router = APIRouter(tags=["Curriculum"])


@router.get("/categories", response_model=ApiResponse[list[CategorySummary]])
async def list_categories(
    request: Request,
    db: DbSession,
) -> ApiResponse[list[CategorySummary]]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.list_categories(db))


@router.get("/topics", response_model=ApiResponse[list[TopicSummary]])
async def list_topics(
    request: Request,
    db: DbSession,
    search: Annotated[str | None, Query(max_length=120)] = None,
    category: Annotated[str | None, Query(max_length=64)] = None,
    difficulty: Annotated[Literal["beginner", "intermediate", "advanced"] | None, Query()] = None,
    implementation_status: Annotated[
        Literal["full", "guided", "catalog_only"] | None, Query()
    ] = None,
    featured: Annotated[bool, Query()] = False,
    sort_by: Annotated[
        Literal["recommended", "curriculum", "difficulty", "title"], Query()
    ] = "recommended",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 20,
) -> ApiResponse[list[TopicSummary]]:
    svc = request.app.state.curriculum_service
    items, pagination = svc.list_topics(
        db,
        search=search,
        category=category,
        difficulty=difficulty,
        implementation_status=implementation_status,
        featured_only=featured,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return ok_response(request, items, pagination=pagination)


@router.get(
    "/topics/{topic_id}",
    response_model=ApiResponse[TopicDetail],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[TopicDetail]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.get_topic(db, topic_id))


@router.get(
    "/topics/{topic_id}/prerequisites",
    response_model=ApiResponse[list[TopicPrerequisiteItem]],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic_prerequisites(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[list[TopicPrerequisiteItem]]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.get_prerequisites(db, topic_id))


@router.get(
    "/topics/{topic_id}/learning-path",
    response_model=ApiResponse[LearningPathResponse],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic_learning_path(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[LearningPathResponse]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.get_learning_path(db, topic_id))


@router.get(
    "/topics/{topic_id}/lessons",
    response_model=ApiResponse[list[LessonSummary]],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic_lessons(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[list[LessonSummary]]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.get_topic_lessons(db, topic_id))


@router.get(
    "/topics/{topic_id}/problems",
    response_model=ApiResponse[list[ProblemSummary]],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic_problems(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[list[ProblemSummary]]:
    svc = request.app.state.curriculum_service
    return ok_response(request, svc.get_topic_problems(db, topic_id))
