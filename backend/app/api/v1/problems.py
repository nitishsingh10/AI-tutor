"""Practice problem discovery and submission evaluation endpoints."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, status

from app.api.deps import CurrentUser, DbSession, RateLimitAI, RateLimitCode
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.curriculum import ProblemSummary
from app.schemas.problem import (
    CreateSubmissionRequest,
    ProblemDetail,
    SubmissionExplainResponse,
    SubmissionHintResponse,
    SubmissionResponse,
)

router = APIRouter(tags=["Practice & Submissions"])


@router.get("/problems", response_model=ApiResponse[list[ProblemSummary]])
async def list_problems(
    request: Request,
    db: DbSession,
    topic_id: Annotated[str | None, Query()] = None,
    difficulty: Annotated[Literal["easy", "medium", "hard"] | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ApiResponse[list[ProblemSummary]]:
    svc = request.app.state.practice_service
    items, pagination = svc.list_problems(
        db,
        topic_id=topic_id,
        difficulty=difficulty,
        search=search,
        page=page,
        page_size=page_size,
    )
    return ok_response(request, items, pagination=pagination)


@router.get(
    "/problems/{problem_id}",
    response_model=ApiResponse[ProblemDetail],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_problem(
    problem_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[ProblemDetail]:
    svc = request.app.state.practice_service
    return ok_response(request, svc.get_problem(db, problem_id))


@router.post(
    "/problems/{problem_id}/submissions",
    response_model=ApiResponse[SubmissionResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def create_submission(
    problem_id: str,
    req: CreateSubmissionRequest,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitCode,
) -> ApiResponse[SubmissionResponse]:
    svc = request.app.state.practice_service
    return ok_response(
        request,
        svc.submit_solution(db, user_id=user.id, problem_id=problem_id, req=req),
    )


@router.get(
    "/submissions/{submission_id}",
    response_model=ApiResponse[SubmissionResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def get_submission(
    submission_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[SubmissionResponse]:
    svc = request.app.state.practice_service
    return ok_response(
        request, svc.get_submission(db, user_id=user.id, submission_id=submission_id)
    )


@router.post(
    "/submissions/{submission_id}/hint",
    response_model=ApiResponse[SubmissionHintResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def hint_submission(
    submission_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitAI,
) -> ApiResponse[SubmissionHintResponse]:
    svc = request.app.state.practice_service
    return ok_response(
        request,
        await svc.get_submission_hint(db, user_id=user.id, submission_id=submission_id),
    )


@router.post(
    "/submissions/{submission_id}/explain",
    response_model=ApiResponse[SubmissionExplainResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def explain_submission(
    submission_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitAI,
) -> ApiResponse[SubmissionExplainResponse]:
    svc = request.app.state.practice_service
    return ok_response(
        request,
        await svc.explain_submission(db, user_id=user.id, submission_id=submission_id),
    )
