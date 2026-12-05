"""Structured DSA assessment creation, answering, and semantic results endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import CurrentUser, DbSession, RateLimitAI
from app.core.middleware import ok_response
from app.schemas.assessment import (
    AssessmentPublicResponse,
    AssessmentResultsResponse,
    CreateAssessmentRequest,
    SubmitAnswersRequest,
)
from app.schemas.common import ApiErrorResponse, ApiResponse

router = APIRouter(tags=["Assessments"])


@router.post(
    "/sessions/{session_id}/assessments",
    response_model=ApiResponse[AssessmentPublicResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
async def create_assessment(
    session_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    req: CreateAssessmentRequest | None = None,
) -> ApiResponse[AssessmentPublicResponse]:
    svc = request.app.state.assessment_service
    return ok_response(
        request,
        svc.create_assessment(
            db,
            user_id=user.id,
            session_id=session_id,
            req=req or CreateAssessmentRequest(),
        ),
    )


@router.get(
    "/assessments/{assessment_id}",
    response_model=ApiResponse[AssessmentPublicResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def get_assessment(
    assessment_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[AssessmentPublicResponse]:
    svc = request.app.state.assessment_service
    return ok_response(
        request, svc.get_assessment(db, user_id=user.id, assessment_id=assessment_id)
    )


@router.post(
    "/assessments/{assessment_id}/answers",
    response_model=ApiResponse[AssessmentResultsResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
    },
)
async def submit_assessment_answers(
    assessment_id: str,
    req: SubmitAnswersRequest,
    request: Request,
    user: CurrentUser,
    db: DbSession,
    _: RateLimitAI,
) -> ApiResponse[AssessmentResultsResponse]:
    svc = request.app.state.assessment_service
    res = await svc.submit_answers(db, user_id=user.id, assessment_id=assessment_id, req=req)
    return ok_response(request, res)


@router.get(
    "/assessments/{assessment_id}/results",
    response_model=ApiResponse[AssessmentResultsResponse],
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def get_assessment_results(
    assessment_id: str,
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> ApiResponse[AssessmentResultsResponse]:
    svc = request.app.state.assessment_service
    return ok_response(
        request, svc.get_results(db, user_id=user.id, assessment_id=assessment_id)
    )
