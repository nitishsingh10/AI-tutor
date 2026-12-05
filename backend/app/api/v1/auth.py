"""Authentication and guest token endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import CurrentUser, DbSession, RateLimitDefault
from app.core.middleware import ok_response
from app.schemas.auth import (
    AuthTokenResponse,
    GuestAuthRequest,
    LoginRequest,
    RegisterRequest,
    UserProfile,
)
from app.schemas.common import ApiErrorResponse, ApiResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[AuthTokenResponse],
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
async def register_user(
    req: RegisterRequest,
    request: Request,
    db: DbSession,
    _: RateLimitDefault,
) -> ApiResponse[AuthTokenResponse]:
    auth_service = request.app.state.auth_service
    return ok_response(request, auth_service.register(db, req))


@router.post(
    "/login",
    response_model=ApiResponse[AuthTokenResponse],
    responses={401: {"model": ApiErrorResponse}},
)
async def login_user(
    req: LoginRequest,
    request: Request,
    db: DbSession,
    _: RateLimitDefault,
) -> ApiResponse[AuthTokenResponse]:
    auth_service = request.app.state.auth_service
    return ok_response(request, auth_service.login(db, req))


@router.post(
    "/guest",
    response_model=ApiResponse[AuthTokenResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_guest_user(
    request: Request,
    db: DbSession,
    _: RateLimitDefault,
    req: GuestAuthRequest | None = None,
) -> ApiResponse[AuthTokenResponse]:
    auth_service = request.app.state.auth_service
    return ok_response(request, auth_service.create_guest(db, req or GuestAuthRequest()))


@router.get(
    "/me",
    response_model=ApiResponse[UserProfile],
    responses={401: {"model": ApiErrorResponse}},
)
async def get_me(
    request: Request,
    user: CurrentUser,
) -> ApiResponse[UserProfile]:
    auth_service = request.app.state.auth_service
    return ok_response(request, auth_service.to_profile(user))
