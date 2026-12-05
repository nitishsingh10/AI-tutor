"""Learner progress, history, recommendations, weak topics, and mastery endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import CurrentUser, DbSession
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.progress import (
    HistoryEventItem,
    MasteryOverviewResponse,
    ProgressSummaryResponse,
    RecommendationItem,
    WeakTopicItem,
)

router = APIRouter(prefix="/users/me", tags=["Progress & Recommendations"])


@router.get(
    "/progress",
    response_model=ApiResponse[ProgressSummaryResponse],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_my_progress(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[ProgressSummaryResponse]:
    svc = request.app.state.progress_service
    return ok_response(request, svc.get_progress_summary(db, user.id))


@router.get(
    "/history",
    response_model=ApiResponse[list[HistoryEventItem]],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_my_history(
    request: Request,
    user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ApiResponse[list[HistoryEventItem]]:
    svc = request.app.state.progress_service
    return ok_response(request, svc.get_history(db, user.id, limit=limit))


@router.get(
    "/recommendations",
    response_model=ApiResponse[list[RecommendationItem]],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_my_recommendations(
    request: Request,
    user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=20)] = 6,
) -> ApiResponse[list[RecommendationItem]]:
    svc = request.app.state.progress_service
    return ok_response(request, svc.get_recommendations(db, user.id, limit=limit))


@router.get(
    "/weak-topics",
    response_model=ApiResponse[list[WeakTopicItem]],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_my_weak_topics(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[list[WeakTopicItem]]:
    svc = request.app.state.progress_service
    return ok_response(request, svc.get_weak_topics(db, user.id))


@router.get(
    "/mastery",
    response_model=ApiResponse[MasteryOverviewResponse],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_my_mastery(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[MasteryOverviewResponse]:
    svc = request.app.state.progress_service
    return ok_response(request, svc.get_mastery(db, user.id))
