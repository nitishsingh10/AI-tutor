"""FastAPI application entrypoint for the AI Programming Learning Companion."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import Settings, configure_logging
from app.contracts.session import (
    CreateSessionRequest,
    InteractionRequest,
    InteractionResponse,
)
from app.engines.assessment import AssessmentEngine
from app.engines.guard import InputGuard
from app.engines.sandbox import (
    SandboxEvaluationResult,
    SandboxRunResult,
    SupportedLanguage,
    execute_sandbox_code,
    run_binary_search_sandbox,
)
from app.engines.tutor import TutorEngine
from app.engines.visualization_planner import VisualizationPlanner
from app.modules.registry import (
    ModuleRegistry,
    create_full_dsa_registry,
)
from app.orchestrator.orchestrator import LearningOrchestrator
from app.policy.engine import RunAlreadyCompletedError, TutoringPolicyEngine
from app.providers.base import AIProvider
from app.providers.factory import create_provider
from app.retrieval.retriever import StructuredSectionRetriever
from app.sessions.store import InMemorySessionStore, SessionNotFoundError


class SandboxCodeRequest(BaseModel):
    code: str


class ExecuteCodeRequest(BaseModel):
    language: SupportedLanguage = "python"
    code: str
    stdin: str = Field(default="", max_length=2000)


def create_app(
    *,
    settings: Settings | None = None,
    provider: AIProvider | None = None,
    registry: ModuleRegistry | None = None,
) -> FastAPI:
    """Application factory enabling clean dependency injection for tests and deployment."""
    cfg = settings or Settings()
    configure_logging(cfg)

    active_registry = registry or create_full_dsa_registry(cfg.active_module_id)
    active_provider = provider or create_provider(cfg)
    retriever = StructuredSectionRetriever()
    store = InMemorySessionStore()

    orchestrator = LearningOrchestrator(
        registry=active_registry,
        store=store,
        guard=InputGuard(),
        assessment_engine=AssessmentEngine(
            active_provider,
            retriever,
            enable_critique_escalation=cfg.enable_critique_escalation,
        ),
        policy_engine=TutoringPolicyEngine(),
        tutor_engine=TutorEngine(active_provider, retriever),
        viz_planner=VisualizationPlanner(),
    )

    app = FastAPI(
        title="AI Programming Learning Companion",
        version="0.2.0",
        description="Teach, Don't Tell — Full DSA Socratic Learning Companion",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    app.state.settings = cfg
    app.state.provider = active_provider
    app.state.registry = active_registry
    app.state.orchestrator = orchestrator

    @app.get("/api/health")
    async def health() -> dict[str, object]:
        provider_health = active_provider.health().model_dump()
        return {
            "status": "ok",
            "provider": provider_health,
            "active_module": active_registry.get_active().module_id,
            "registered_modules": active_registry.list_registered_ids(),
        }

    @app.get("/api/modules")
    async def list_modules() -> dict[str, object]:
        return {
            "default_module": active_registry.get_active().module_id,
            "modules": active_registry.list_catalog(),
        }

    @app.post("/api/sessions", response_model=InteractionResponse, status_code=status.HTTP_201_CREATED)
    async def create_session(req: CreateSessionRequest | None = None) -> InteractionResponse:
        try:
            return await orchestrator.start_session(req)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/sessions/{session_id}", response_model=InteractionResponse)
    async def get_session(session_id: str) -> InteractionResponse:
        try:
            return await orchestrator.get_session_view(session_id)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc

    @app.post("/api/sessions/{session_id}/interact", response_model=InteractionResponse)
    async def interact(session_id: str, req: InteractionRequest) -> InteractionResponse:
        try:
            return await orchestrator.handle_interaction(session_id, req)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc
        except RunAlreadyCompletedError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/sessions/{session_id}/reset", response_model=InteractionResponse)
    async def reset_session(session_id: str) -> InteractionResponse:
        try:
            return await orchestrator.reset_session(session_id)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc

    @app.post("/api/sandbox/execute", response_model=SandboxRunResult)
    async def execute_code_in_sandbox(req: ExecuteCodeRequest) -> SandboxRunResult:
        return execute_sandbox_code(req.language, req.code, req.stdin)

    @app.post("/api/sessions/{session_id}/sandbox", response_model=SandboxEvaluationResult)
    async def evaluate_sandbox_code(
        session_id: str,
        req: SandboxCodeRequest,
    ) -> SandboxEvaluationResult:
        try:
            session_view = await orchestrator.get_session_view(session_id)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc
        module = active_registry.get(session_view.module_id)
        card = module.get_concept_card()
        return run_binary_search_sandbox(req.code, card.optional_coding_test_cases)

    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

    return app


app = create_app()
