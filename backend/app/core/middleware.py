"""Request ID middleware and standardized API envelope helpers."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, TypeVar

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.schemas.common import (
    ApiErrorResponse,
    ApiResponse,
    ErrorBody,
    ErrorDetail,
    MetaInfo,
    PaginationMeta,
)

T = TypeVar("T")


def utc_iso_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def get_request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if isinstance(rid, str) and rid:
        return rid
    return f"req_{uuid.uuid4().hex[:12]}"


def build_meta(request: Request, pagination: PaginationMeta | None = None) -> MetaInfo:
    return MetaInfo(
        request_id=get_request_id(request),
        timestamp=utc_iso_now(),
        pagination=pagination,
    )


def ok_response(
    request: Request,
    data: T,
    *,
    pagination: PaginationMeta | None = None,
) -> ApiResponse[T]:
    return ApiResponse(
        success=True,
        data=data,
        meta=build_meta(request, pagination=pagination),
    )


def error_response(
    request: Request,
    *,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> ApiErrorResponse:
    parsed_details = [
        ErrorDetail(field=str(d.get("field", "")), issue=str(d.get("issue", "")))
        for d in (details or [])
    ]
    return ApiErrorResponse(
        success=False,
        error=ErrorBody(code=code, message=message, details=parsed_details),
        meta=build_meta(request),
    )


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Assigns or propagates a unique request identifier on every HTTP request."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        incoming = request.headers.get("X-Request-ID", "").strip()
        request_id = incoming[:64] if incoming else f"req_{uuid.uuid4().hex[:12]}"
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
