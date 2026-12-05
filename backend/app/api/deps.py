"""FastAPI dependency providers for DB sessions, authentication, and rate limiting."""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Annotated, Any

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.errors import RateLimitExceededError, UnauthorizedError
from app.db.models import UserModel


def get_db(request: Request) -> Generator[Session, None, None]:
    session_factory = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def _extract_bearer_token(
    authorization: str | None,
    x_learner_token: str | None,
) -> str | None:
    if authorization:
        parts = authorization.strip().split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise UnauthorizedError("Authorization header must use Bearer <token> format.")
        return parts[1].strip()
    if x_learner_token:
        return x_learner_token.strip()
    return None


def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_learner_token: Annotated[str | None, Header()] = None,
) -> UserModel:
    token = _extract_bearer_token(authorization, x_learner_token)
    if not token:
        raise UnauthorizedError(
            "Authentication required. Obtain a token via /api/v1/auth/guest, /register, or /login."
        )
    return request.app.state.auth_service.resolve_user(db, token)


def get_optional_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_learner_token: Annotated[str | None, Header()] = None,
) -> UserModel | None:
    token = _extract_bearer_token(authorization, x_learner_token)
    if not token:
        return None
    return request.app.state.auth_service.resolve_user(db, token)


def rate_limit(bucket: str) -> Callable[..., Any]:
    """Dependency enforcing per-bucket sliding window rate limits."""

    async def _limiter(
        request: Request,
        authorization: Annotated[str | None, Header()] = None,
        x_learner_token: Annotated[str | None, Header()] = None,
    ) -> None:
        cfg = request.app.state.settings
        limiter = request.app.state.rate_limiter
        limit_map = {
            "ai": cfg.rate_limit_ai_rpm,
            "code": cfg.rate_limit_code_rpm,
            "default": cfg.rate_limit_default_rpm,
        }
        limit = limit_map.get(bucket, cfg.rate_limit_default_rpm)
        ident = (
            authorization[:32]
            if authorization
            else (
                x_learner_token[:32]
                if x_learner_token
                else (request.client.host if request.client else "unknown")
            )
        )
        allowed, _remaining, retry_after = await limiter.check(
            bucket=bucket, identity=ident, limit_per_minute=limit
        )
        if not allowed:
            raise RateLimitExceededError(retry_after)

    return _limiter


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[UserModel, Depends(get_current_user)]
OptionalUser = Annotated[UserModel | None, Depends(get_optional_user)]
RateLimitAI = Annotated[None, Depends(rate_limit("ai"))]
RateLimitCode = Annotated[None, Depends(rate_limit("code"))]
RateLimitDefault = Annotated[None, Depends(rate_limit("default"))]
