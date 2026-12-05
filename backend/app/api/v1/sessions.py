"""Learning session CRUD and lifecycle endpoints with strict ownership enforcement."""

from __future__ import annotations

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, status

from app.api.deps import CurrentUser, DbSession
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse, PaginationMeta
from app.schemas.session import (
    CreateSessionV1Request,
    SessionResponse,
    UpdateSessionV1Request,
)

router = APIRouter(prefix="/sessions", tags=["Learning Sessions"])


@router.post(
    "",
    response_model=ApiResponse[SessionResponse],
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ApiErrorResponse}, 404: {"model": ApiErrorResponse}},
)
async def create_session(
    request: Request,
    user: CurrentUser,
    db: DbSession,
    req: CreateSessionV1Request | None = None,
) -> ApiResponse[SessionResponse]:
    svc = request.app.state.session_service
    return ok_response(
        request,
        svc.create_session(db, user_id=user.id, req=req or CreateSessionV1Request()),
    )


@router.get(
    "",
    response_model=ApiResponse[list[SessionResponse]],
    responses={401: {"model": ApiErrorResponse}},
)
async def list_sessions(
    request: Request,
    user: CurrentUser,
    db: DbSession,
    topic_id: Annotated[str | None, Query()] = None,
    session_status: Annotated[
        Literal["active", "completed"] | None, Query(alias="status")
    ] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ApiResponse[list[SessionResponse]]:
    svc = request.app.state.session_service
    items, total = svc.list_sessions(
        db,
        user_id=user.id,
        topic_id=topic_id,
        status_filter=session_status,
        limit=page_size,
        offset=(page - 1) * page_size,
    )
    total_pages = math.ceil(total / page_size) if total else 0
    return ok_response(
        request,
        items,
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        ),
    )


@router.get(
    "/{session_id}",
    response_model=ApiResponse[SessionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def get_session(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[SessionResponse]:
    svc = request.app.state.session_service
    return ok_response(request, svc.get_session(db, user_id=user.id, session_id=session_id))


@router.patch(
    "/{session_id}",
    response_model=ApiResponse[SessionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def update_session(
    session_id: str,
    req: UpdateSessionV1Request,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[SessionResponse]:
    svc = request.app.state.session_service
    return ok_response(
        request, svc.update_session(db, user_id=user.id, session_id=session_id, req=req)
    )


@router.delete(
    "/{session_id}",
    response_model=ApiResponse[dict[str, str]],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def delete_session(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[dict[str, str]]:
    svc = request.app.state.session_service
    return ok_response(request, svc.delete_session(db, user_id=user.id, session_id=session_id))


@router.post(
    "/{session_id}/complete",
    response_model=ApiResponse[SessionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def complete_session(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[SessionResponse]:
    svc = request.app.state.session_service
    return ok_response(request, svc.complete_session(db, user_id=user.id, session_id=session_id))


@router.post(
    "/{session_id}/reset",
    response_model=ApiResponse[SessionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def reset_session(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[SessionResponse]:
    svc = request.app.state.session_service
    return ok_response(request, svc.reset_session(db, user_id=user.id, session_id=session_id))
