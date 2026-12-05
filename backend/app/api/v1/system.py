"""System health and frontend-safe configuration endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.middleware import ok_response
from app.db.models import TopicModel
from app.schemas.common import ApiResponse
from app.schemas.system import ConfigData, DependencyHealth, HealthData

router = APIRouter(tags=["System"])


@router.get("/health", response_model=ApiResponse[HealthData])
async def get_health(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> ApiResponse[HealthData]:
    cfg = request.app.state.settings
    provider = request.app.state.provider
    code_exec = request.app.state.code_exec

    try:
        topics_count = int(db.scalar(select(func.count(TopicModel.id))) or 0)
        db_health = DependencyHealth(status="ready", detail="Database connection healthy")
    except SQLAlchemyError:
        topics_count = 0
        db_health = DependencyHealth(status="unavailable", detail="Database check failed")

    exec_avail = code_exec.is_available()
    exec_status = "ready" if exec_avail else ("disabled" if code_exec.mode == "disabled" else "unavailable")
    provider_info = provider.health().model_dump()

    overall = "ok" if db_health.status == "ready" else "degraded"
    return ok_response(
        request,
        HealthData(
            status=overall,
            version="1.0.0",
            environment=cfg.app_env,
            database=db_health,
            ai_provider=provider_info,
            code_execution=DependencyHealth(
                status=exec_status,
                detail=f"mode={code_exec.mode}",
            ),
            curriculum_topics_count=topics_count,
        ),
    )


@router.get("/config", response_model=ApiResponse[ConfigData])
async def get_config(request: Request) -> ApiResponse[ConfigData]:
    cfg = request.app.state.settings
    code_exec = request.app.state.code_exec
    return ok_response(
        request,
        ConfigData(
            api_version="v1",
            supported_languages=["python", "javascript", "cpp", "java"],
            learner_levels=["beginner", "intermediate", "advanced"],
            learning_modes=[
                "teaching",
                "guided",
                "practice",
                "debugging",
                "revision",
                "deep_dive",
            ],
            featured_topic_id=cfg.active_module_id,
            features={
                "sse_streaming": True,
                "websockets": False,
                "simulators": True,
                "assessments": True,
                "practice_problems": True,
                "code_execution": code_exec.is_available(),
                "custom_topics": True,
            },
            auth_modes=["bearer_register_login", "bearer_guest"],
            streaming_protocols={"sse": True, "websocket": False},
            code_execution_mode=code_exec.mode,
        ),
    )
