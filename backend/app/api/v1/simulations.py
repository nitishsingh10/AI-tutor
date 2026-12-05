"""Algorithm simulation and visualization trace endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import DbSession, OptionalUser
from app.core.middleware import ok_response
from app.schemas.common import ApiErrorResponse, ApiResponse
from app.schemas.simulation import (
    CreateSimulationRequest,
    SimulationTraceResponse,
    StepSimulationRequest,
    TopicVisualizationResponse,
)

router = APIRouter(tags=["Simulations & Visualization"])


@router.get(
    "/topics/{topic_id}/visualization",
    response_model=ApiResponse[TopicVisualizationResponse],
    responses={404: {"model": ApiErrorResponse}},
)
async def get_topic_visualization(
    topic_id: str,
    request: Request,
    db: DbSession,
) -> ApiResponse[TopicVisualizationResponse]:
    svc = request.app.state.simulation_service
    return ok_response(request, svc.get_topic_visualization(db, topic_id))


@router.post(
    "/simulations",
    response_model=ApiResponse[SimulationTraceResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
async def create_simulation(
    req: CreateSimulationRequest,
    request: Request,
    user: OptionalUser,
    db: DbSession,
) -> ApiResponse[SimulationTraceResponse]:
    svc = request.app.state.simulation_service
    return ok_response(
        request,
        svc.create_simulation(db, user_id=user.id if user else None, req=req),
    )


@router.get(
    "/simulations/{simulation_id}",
    response_model=ApiResponse[SimulationTraceResponse],
    responses={403: {"model": ApiErrorResponse}, 404: {"model": ApiErrorResponse}},
)
async def get_simulation(
    simulation_id: str,
    request: Request,
    user: OptionalUser,
    db: DbSession,
) -> ApiResponse[SimulationTraceResponse]:
    svc = request.app.state.simulation_service
    return ok_response(
        request,
        svc.get_simulation(db, simulation_id=simulation_id, user_id=user.id if user else None),
    )


@router.post(
    "/simulations/{simulation_id}/step",
    response_model=ApiResponse[SimulationTraceResponse],
    responses={
        400: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
    },
)
async def step_simulation(
    simulation_id: str,
    request: Request,
    user: OptionalUser,
    db: DbSession,
    req: StepSimulationRequest | None = None,
) -> ApiResponse[SimulationTraceResponse]:
    svc = request.app.state.simulation_service
    return ok_response(
        request,
        svc.step_simulation(
            db,
            simulation_id=simulation_id,
            user_id=user.id if user else None,
            req=req or StepSimulationRequest(),
        ),
    )


@router.post(
    "/simulations/{simulation_id}/reset",
    response_model=ApiResponse[SimulationTraceResponse],
    responses={403: {"model": ApiErrorResponse}, 404: {"model": ApiErrorResponse}},
)
async def reset_simulation(
    simulation_id: str,
    request: Request,
    user: OptionalUser,
    db: DbSession,
) -> ApiResponse[SimulationTraceResponse]:
    svc = request.app.state.simulation_service
    return ok_response(
        request,
        svc.reset_simulation(db, simulation_id=simulation_id, user_id=user.id if user else None),
    )
