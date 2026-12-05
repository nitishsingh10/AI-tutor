"""Visualization and persistent deterministic simulation service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import BadRequestError, ForbiddenError, NotFoundError
from app.db.models import SessionModel, SimulationModel, TopicModel
from app.schemas.simulation import (
    ComplexityMetadata,
    CreateSimulationRequest,
    SimulationStepFrame,
    SimulationTraceResponse,
    StepSimulationRequest,
    TopicVisualizationResponse,
)
from app.services.progress_service import ProgressService
from app.simulators.registry import SimulatorRegistry


class SimulationService:
    """Orchestrates deterministic simulation creation, stepping, resetting, and topic visualization."""

    def __init__(
        self,
        registry: SimulatorRegistry,
        progress_service: ProgressService,
    ) -> None:
        self._registry = registry
        self._progress = progress_service

    def get_topic_visualization(self, db: Session, topic_id: str) -> TopicVisualizationResponse:
        topic = db.get(TopicModel, topic_id)
        if topic is None:
            raise NotFoundError("Topic", topic_id)

        if not self._registry.supports(topic_id):
            return TopicVisualizationResponse(
                topic_id=topic_id,
                supported=False,
                message=(
                    f"Deterministic visualization is not yet implemented for '{topic.title}' "
                    f"(implementation_status='{topic.implementation_status}')."
                ),
            )

        sim = self._registry.get(topic_id)
        default_in = sim.default_input()
        init_state, frames = sim.execute(default_in)
        now = datetime.now(UTC)
        sample_trace = self._assemble_trace(
            simulation_id="preview_" + sim.algorithm_id,
            algorithm_id=sim.algorithm_id,
            topic_id=topic_id,
            viz_type=sim.viz_type,
            input_data=default_in,
            initial_state=init_state,
            steps=[f.model_dump() for f in frames],
            current_step=0,
            complexity=sim.complexity_metadata.model_dump(),
            created_at=now,
            updated_at=now,
        )
        return TopicVisualizationResponse(
            topic_id=topic_id,
            supported=True,
            algorithm_id=sim.algorithm_id,
            viz_type=sim.viz_type,
            default_input=default_in,
            input_schema_description=sim.input_schema_description(),
            sample_trace=sample_trace,
            message="Deterministic execution trace available.",
        )

    def create_simulation(
        self,
        db: Session,
        *,
        user_id: str | None,
        req: CreateSimulationRequest,
    ) -> SimulationTraceResponse:
        identifier = req.algorithm_id or req.topic_id
        if not identifier:
            raise BadRequestError(
                "Provide either 'topic_id' or 'algorithm_id' to start a simulation.",
                code="MISSING_ALGORITHM_IDENTIFIER",
            )

        topic_id = req.topic_id or identifier
        if req.topic_id and db.get(TopicModel, req.topic_id) is None:
            raise NotFoundError("Topic", req.topic_id)

        sim = self._registry.get(identifier)
        if not req.topic_id:
            topic_id = sim.topic_ids[0]

        raw_input = req.input_data if req.input_data is not None else sim.default_input()
        validated = sim.validate_input(raw_input)
        init_state, frames = sim.execute(validated)
        total_steps = len(frames)
        step_idx = min(max(0, req.start_at_step), total_steps)
        status = self._status_for_step(step_idx, total_steps)

        session_row: SessionModel | None = None
        if req.session_id:
            session_row = db.get(SessionModel, req.session_id)
            if session_row is None:
                raise NotFoundError("Session", req.session_id)
            if user_id and session_row.user_id != user_id:
                raise ForbiddenError("You do not own the referenced session.")

        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        model = SimulationModel(
            id=sim_id,
            user_id=user_id,
            session_id=req.session_id,
            topic_id=topic_id,
            algorithm_id=sim.algorithm_id,
            viz_type=sim.viz_type,
            input_data=validated,
            initial_state=init_state,
            steps=[f.model_dump() for f in frames],
            current_step=step_idx,
            total_steps=total_steps,
            completion_status=status,
            complexity_metadata=sim.complexity_metadata.model_dump(),
        )
        db.add(model)
        db.flush()

        trace = self._model_to_trace(model)

        if session_row is not None:
            session_row.active_simulation_id = sim_id
            session_row.simulator_state = self._session_snapshot(trace)

        if user_id and db.get(TopicModel, topic_id) is not None:
            prog = self._progress.get_or_create_topic_progress(db, user_id=user_id, topic_id=topic_id)
            prog.simulations_count += 1
            self._progress.record_event(
                db,
                user_id=user_id,
                topic_id=topic_id,
                session_id=req.session_id,
                event_type="simulation_run",
                event_data={"simulation_id": sim_id, "algorithm_id": sim.algorithm_id},
            )
            self._progress.recompute_mastery(db, user_id=user_id, topic_id=topic_id)

        db.commit()
        db.refresh(model)
        return self._model_to_trace(model)

    def get_simulation(
        self,
        db: Session,
        *,
        simulation_id: str,
        user_id: str | None,
    ) -> SimulationTraceResponse:
        model = self._get_owned_simulation(db, simulation_id, user_id)
        return self._model_to_trace(model)

    def step_simulation(
        self,
        db: Session,
        *,
        simulation_id: str,
        user_id: str | None,
        req: StepSimulationRequest,
    ) -> SimulationTraceResponse:
        model = self._get_owned_simulation(db, simulation_id, user_id)
        total = model.total_steps

        if req.direction == "forward":
            next_step = min(total, model.current_step + 1)
        elif req.direction == "backward":
            next_step = max(0, model.current_step - 1)
        else:
            if req.step_index is None:
                raise BadRequestError("step_index is required when direction is 'goto'.")
            next_step = min(total, max(0, req.step_index))

        model.current_step = next_step
        model.completion_status = self._status_for_step(next_step, total)
        trace = self._model_to_trace(model)

        if model.session_id:
            session_row = db.get(SessionModel, model.session_id)
            if session_row is not None:
                session_row.simulator_state = self._session_snapshot(trace)

        db.commit()
        db.refresh(model)
        return self._model_to_trace(model)

    def reset_simulation(
        self,
        db: Session,
        *,
        simulation_id: str,
        user_id: str | None,
    ) -> SimulationTraceResponse:
        model = self._get_owned_simulation(db, simulation_id, user_id)
        model.current_step = 0
        model.completion_status = self._status_for_step(0, model.total_steps)
        trace = self._model_to_trace(model)

        if model.session_id:
            session_row = db.get(SessionModel, model.session_id)
            if session_row is not None:
                session_row.simulator_state = self._session_snapshot(trace)

        db.commit()
        db.refresh(model)
        return self._model_to_trace(model)

    def _get_owned_simulation(
        self, db: Session, simulation_id: str, user_id: str | None
    ) -> SimulationModel:
        model = db.get(SimulationModel, simulation_id)
        if model is None:
            raise NotFoundError("Simulation", simulation_id)
        if model.user_id is not None and model.user_id != user_id:
            raise ForbiddenError("You do not have permission to access this simulation.")
        return model

    def _status_for_step(self, current_step: int, total_steps: int) -> str:
        if total_steps == 0 or current_step >= total_steps:
            return "completed"
        if current_step == 0:
            return "ready"
        return "in_progress"

    def _session_snapshot(self, trace: SimulationTraceResponse) -> dict[str, Any]:
        return {
            "simulation_id": trace.simulation_id,
            "algorithm_id": trace.algorithm_id,
            "current_step": trace.current_step,
            "total_steps": trace.total_steps,
            "completion_status": trace.completion_status,
            "operation_performed": trace.operation_performed,
        }

    def _model_to_trace(self, model: SimulationModel) -> SimulationTraceResponse:
        return self._assemble_trace(
            simulation_id=model.id,
            algorithm_id=model.algorithm_id,
            topic_id=model.topic_id,
            viz_type=model.viz_type,
            input_data=dict(model.input_data or {}),
            initial_state=dict(model.initial_state or {}),
            steps=list(model.steps or []),
            current_step=model.current_step,
            complexity=dict(model.complexity_metadata or {}),
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _assemble_trace(
        self,
        *,
        simulation_id: str,
        algorithm_id: str,
        topic_id: str,
        viz_type: str,
        input_data: dict[str, Any],
        initial_state: dict[str, Any],
        steps: list[dict[str, Any]],
        current_step: int,
        complexity: dict[str, Any],
        created_at: datetime,
        updated_at: datetime,
    ) -> SimulationTraceResponse:
        total_steps = len(steps)
        clamped = min(max(0, current_step), total_steps)
        status = self._status_for_step(clamped, total_steps)

        if clamped == 0:
            active = initial_state
        else:
            active = steps[clamped - 1]

        return SimulationTraceResponse(
            simulation_id=simulation_id,
            algorithm_id=algorithm_id,
            topic_id=topic_id,
            viz_type=viz_type,
            input=input_data,
            current_step=clamped,
            total_steps=total_steps,
            current_state=dict(active.get("state", active)),
            operation_performed=str(active.get("operation_performed", "initialize")),
            variables=dict(active.get("variables", {})),
            data_structure_state=dict(active.get("data_structure_state", {})),
            explanation=str(active.get("explanation", "")),
            completion_status=status,  # type: ignore[arg-type]
            is_completed=(status == "completed"),
            complexity_metadata=ComplexityMetadata.model_validate(complexity),
            steps=[SimulationStepFrame.model_validate(s) for s in steps],
            is_deterministic=True,
            created_at=created_at,
            updated_at=updated_at,
        )
