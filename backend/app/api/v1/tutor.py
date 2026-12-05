"""AI Tutor messaging and SSE streaming endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, DbSession, RateLimitAI
from app.core.errors import ConflictError
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.session import SessionStatus
from app.schemas.tutor import (
    MessagesListResponse,
    SendMessageRequest,
    TutorMessageResponse,
)

router = APIRouter(prefix="/sessions", tags=["AI Tutor"])


@router.get(
    "/{session_id}/messages",
    response_model=ApiResponse[MessagesListResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def get_session_messages(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[MessagesListResponse]:
    svc = request.app.state.tutor_service
    return ok_response(request, svc.list_messages(db, user_id=user.id, session_id=session_id))


@router.post(
    "/{session_id}/messages",
    response_model=ApiResponse[TutorMessageResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def send_tutor_message(
    session_id: str,
    req: SendMessageRequest,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitAI,
) -> ApiResponse[TutorMessageResponse]:
    svc = request.app.state.tutor_service
    reply = await svc.send_message(db, user_id=user.id, session_id=session_id, req=req)
    return ok_response(request, reply)


@router.post(
    "/{session_id}/messages/stream",
    responses={
        200: {
            "description": "Server-Sent Events stream of tutor message_start, content_delta, tutor_state, message_complete, or error events.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        },
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def stream_tutor_message(
    session_id: str,
    req: SendMessageRequest,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitAI,
) -> StreamingResponse:
    session_svc = request.app.state.session_service
    tutor_svc = request.app.state.tutor_service
    session = session_svc.get_owned_session_model(db, user_id=user.id, session_id=session_id)
    if (
        session.status == SessionStatus.COMPLETED.value or session.turns_used >= 3
    ) and not tutor_svc.has_idempotent_reply(db, session_id=session_id, request_id=req.request_id):
        raise ConflictError(
            "Maximum 3 tutor turns reached for this run. Start a new run to continue.",
            code="SESSION_COMPLETED",
        )

    async def event_generator():
        async for chunk in tutor_svc.stream_message(
            db, request=request, user_id=user.id, session_id=session_id, req=req
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
