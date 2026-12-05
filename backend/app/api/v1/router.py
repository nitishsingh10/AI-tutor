"""Version 1 API router aggregation."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    assessments,
    auth,
    code,
    curriculum,
    lessons,
    problems,
    progress,
    sessions,
    simulations,
    system,
    tutor,
)

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(system.router)
v1_router.include_router(auth.router)
v1_router.include_router(curriculum.router)
v1_router.include_router(sessions.router)
v1_router.include_router(lessons.router)
v1_router.include_router(tutor.router)
v1_router.include_router(simulations.router)
v1_router.include_router(problems.router)
v1_router.include_router(assessments.router)
v1_router.include_router(progress.router)
v1_router.include_router(code.router)
