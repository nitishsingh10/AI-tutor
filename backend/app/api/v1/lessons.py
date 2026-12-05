"""Structured lesson retrieval and session lesson progression endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, DbSession
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.lesson import LessonDetail, LessonProgressResult

router = APIRouter(tags=["Lessons"])


@router.get(
    "/lessons/{lesson_id}",
    response_model=ApiResponse[LessonDetail],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_lesson(
    lesson_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[LessonDetail]:
    svc = request.app.state.learning_service
    return ok_response(request, svc.get_lesson(db, lesson_id))


@router.post(
    "/sessions/{session_id}/lessons/{lesson_id}/start",
    response_model=ApiResponse[LessonProgressResult],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def start_session_lesson(
    session_id: str,
    lesson_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[LessonProgressResult]:
    svc = request.app.state.learning_service
    return ok_response(
        request,
        svc.start_lesson(db, user_id=user.id, session_id=session_id, lesson_id=lesson_id),
    )


@router.post(
    "/sessions/{session_id}/lessons/{lesson_id}/complete",
    response_model=ApiResponse[LessonProgressResult],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def complete_session_lesson(
    session_id: str,
    lesson_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[LessonProgressResult]:
    svc = request.app.state.learning_service
    return ok_response(
        request,
        svc.complete_lesson(db, user_id=user.id, session_id=session_id, lesson_id=lesson_id),
    )
