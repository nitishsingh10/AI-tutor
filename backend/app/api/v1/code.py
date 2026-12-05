"""Isolated code execution and language runtime endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import CurrentUser, DbSession, RateLimitCode
from app.core.errors import ServiceUnavailableAppError
from app.core.middleware import ok_response
from app.schemas.code import (
    CodeExecutionResponse,
    CodeRunRequest,
    CodeSubmitRequest,
    LanguagesResponse,
)
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.problem import CreateSubmissionRequest, SubmissionResponse

router = APIRouter(prefix="/code", tags=["Code Execution"])


@router.get("/languages", response_model=ApiResponse[LanguagesResponse])
async def get_supported_languages(request: Request) -> ApiResponse[LanguagesResponse]:
    code_exec = request.app.state.code_exec
    return ok_response(request, code_exec.list_languages())


@router.post(
    "/run",
    response_model=ApiResponse[CodeExecutionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
        503: {"model": ApiErrorResponse},
    },
)
async def run_code(
    req: CodeRunRequest,
    request: Request,
    _user: CurrentUser,
    _: RateLimitCode,
) -> ApiResponse[CodeExecutionResponse]:
    code_exec = request.app.state.code_exec
    result = code_exec.run_code(
        language=req.language,
        code=req.code,
        stdin_data=req.stdin,
        require_available=True,
    )
    return ok_response(request, result)


@router.post(
    "/submit",
    response_model=ApiResponse[SubmissionResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
        503: {"model": ApiErrorResponse},
    },
)
async def submit_code(
    req: CodeSubmitRequest,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitCode,
) -> ApiResponse[SubmissionResponse]:
    code_exec = request.app.state.code_exec
    if not code_exec.is_available():
        raise ServiceUnavailableAppError(
            "Code submission execution is unavailable because container-level sandbox isolation is not enabled.",
            code="EXECUTION_UNAVAILABLE",
        )
    practice = request.app.state.practice_service
    sub = practice.submit_solution(
        db,
        user_id=user.id,
        problem_id=req.problem_id,
        req=CreateSubmissionRequest(
            language=req.language,
            code=req.code,
            session_id=req.session_id,
        ),
    )
    return ok_response(request, sub)
