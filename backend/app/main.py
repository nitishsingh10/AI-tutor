"""FastAPI application entrypoint for the AI Tutor DSA Learning Platform."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.api.v1.router import v1_router
from app.config import Settings, configure_logging, redact_secrets
from app.contracts.session import (
    CreateSessionRequest,
    InteractionRequest,
    InteractionResponse,
)
from app.core.errors import AppError
from app.core.middleware import RequestIDMiddleware, error_response
from app.core.rate_limit import SlidingWindowRateLimiter
from app.db.seed import seed_database
from app.db.session import create_db_engine, create_session_factory, init_db_schema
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
from app.services.assessment_service import AssessmentService
from app.services.auth_service import AuthService
from app.services.code_execution_service import CodeExecutionService
from app.services.curriculum_service import CurriculumService
from app.services.learning_service import LearningService
from app.services.practice_service import PracticeService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService
from app.services.simulation_service import SimulationService
from app.services.tutor_service import TutorService
from app.sessions.store import InMemorySessionStore, SessionNotFoundError
from app.simulators.registry import create_default_simulator_registry

logger = logging.getLogger(__name__)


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

    # Database & Seed Initialization
    db_engine = create_db_engine(cfg.database_url)
    init_db_schema(db_engine)
    session_factory = create_session_factory(db_engine)
    if cfg.auto_seed_on_startup:
        with session_factory() as db:
            seed_database(db)

    # Legacy & Core Engines
    active_registry = registry or create_full_dsa_registry(cfg.active_module_id)
    active_provider = provider or create_provider(cfg)
    retriever = StructuredSectionRetriever()
    store = InMemorySessionStore()
    guard = InputGuard()

    orchestrator = LearningOrchestrator(
        registry=active_registry,
        store=store,
        guard=guard,
        assessment_engine=AssessmentEngine(
            active_provider,
            retriever,
            enable_critique_escalation=cfg.enable_critique_escalation,
        ),
        policy_engine=TutoringPolicyEngine(),
        tutor_engine=TutorEngine(active_provider, retriever),
        viz_planner=VisualizationPlanner(),
    )

    # v1 Services
    simulator_registry = create_default_simulator_registry()
    auth_service = AuthService(token_ttl_hours=cfg.auth_token_ttl_hours)
    curriculum_service = CurriculumService()
    progress_service = ProgressService()
    learning_service = LearningService(progress_service)
    session_service = SessionService(progress_service)
    simulation_service = SimulationService(simulator_registry, progress_service)
    code_exec = CodeExecutionService(
        mode=cfg.code_execution_mode,
        docker_image=cfg.docker_sandbox_image,
        timeout_seconds=cfg.code_execution_timeout_seconds,
    )
    tutor_service = TutorService(
        provider=active_provider,
        session_service=session_service,
        progress_service=progress_service,
        simulator_registry=simulator_registry,
        guard=guard,
    )
    practice_service = PracticeService(
        code_exec=code_exec,
        provider=active_provider,
        progress_service=progress_service,
    )
    assessment_service = AssessmentService(
        provider=active_provider,
        session_service=session_service,
        progress_service=progress_service,
        simulator_registry=simulator_registry,
        code_exec=code_exec,
    )
    rate_limiter = SlidingWindowRateLimiter(enabled=cfg.rate_limit_enabled)

    app = FastAPI(
        title="AI Tutor — DSA Learning Platform API",
        version="1.0.0",
        description=(
            "Backend REST + SSE API for the AI-powered Data Structures and Algorithms learning platform. "
            "Features versioned `/api/v1` routes, consistent JSON envelopes, deterministic simulators, "
            "Socratic tutoring with SSE streaming, rubric-backed assessments, practice submissions, "
            "and learner progress tracking."
        ),
        docs_url="/docs" if cfg.enable_swagger_docs else None,
        redoc_url="/redoc" if cfg.enable_swagger_docs else None,
        openapi_url="/openapi.json" if cfg.enable_swagger_docs else None,
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID", "X-Learner-Token"],
    )

    # Wire state
    app.state.settings = cfg
    app.state.db_engine = db_engine
    app.state.session_factory = session_factory
    app.state.provider = active_provider
    app.state.registry = active_registry
    app.state.orchestrator = orchestrator
    app.state.simulator_registry = simulator_registry
    app.state.auth_service = auth_service
    app.state.curriculum_service = curriculum_service
    app.state.progress_service = progress_service
    app.state.learning_service = learning_service
    app.state.session_service = session_service
    app.state.simulation_service = simulation_service
    app.state.code_exec = code_exec
    app.state.tutor_service = tutor_service
    app.state.practice_service = practice_service
    app.state.assessment_service = assessment_service
    app.state.rate_limiter = rate_limiter

    # Exception handlers enforcing standardized ApiErrorResponse on /api/v1/*
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        body = error_response(
            request,
            code=exc.code,
            message=exc.message,
            details=exc.details,
        ).model_dump(mode="json")
        return JSONResponse(status_code=exc.status_code, content=body, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        if not request.url.path.startswith("/api/v1"):
            return JSONResponse(status_code=422, content={"detail": exc.errors()})
        details = [
            {
                "field": ".".join(str(loc) for loc in err.get("loc", []) if loc != "body"),
                "issue": str(err.get("msg", "Invalid field")),
            }
            for err in exc.errors()
        ]
        body = error_response(
            request,
            code="VALIDATION_ERROR",
            message="The request contains invalid fields.",
            details=details,
        ).model_dump(mode="json")
        return JSONResponse(status_code=422, content=body)

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        if not request.url.path.startswith("/api/v1"):
            return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            429: "RATE_LIMIT_EXCEEDED",
            503: "SERVICE_UNAVAILABLE",
        }
        body = error_response(
            request,
            code=code_map.get(exc.status_code, "HTTP_ERROR"),
            message=str(exc.detail),
        ).model_dump(mode="json")
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(Exception)
    async def handle_unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
        safe_err = redact_secrets(str(exc), cfg.configured_secrets())
        logger.exception("Unhandled error on %s: %s", request.url.path, safe_err)
        body = error_response(
            request,
            code="INTERNAL_ERROR",
            message="An internal server error occurred.",
        ).model_dump(mode="json")
        return JSONResponse(status_code=500, content=body)

    # Mount canonical v1 API
    app.include_router(v1_router)

    # Custom OpenAPI schema including BearerAuth security scheme
    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        components = schema.setdefault("components", {})
        sec_schemes = components.setdefault("securitySchemes", {})
        sec_schemes["BearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "OpaqueToken",
            "description": "Obtain a token via POST /api/v1/auth/guest, /register, or /login.",
        }
        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

    # =========================================================================
    # Legacy /api/* compatibility endpoints (preserved for existing v0 client & tests)
    # =========================================================================
    @app.get("/api/health", include_in_schema=False)
    async def health() -> dict[str, object]:
        provider_health = active_provider.health().model_dump()
        return {
            "status": "ok",
            "provider": provider_health,
            "active_module": active_registry.get_active().module_id,
            "registered_modules": active_registry.list_registered_ids(),
        }

    @app.get("/api/modules", include_in_schema=False)
    async def list_modules() -> dict[str, object]:
        return {
            "default_module": active_registry.get_active().module_id,
            "modules": active_registry.list_catalog(),
        }

    @app.post(
        "/api/sessions",
        response_model=InteractionResponse,
        status_code=status.HTTP_201_CREATED,
        include_in_schema=False,
    )
    async def create_session_legacy(req: CreateSessionRequest | None = None) -> InteractionResponse:
        try:
            return await orchestrator.start_session(req)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/sessions/{session_id}", response_model=InteractionResponse, include_in_schema=False)
    async def get_session_legacy(session_id: str) -> InteractionResponse:
        try:
            return await orchestrator.get_session_view(session_id)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc

    @app.post(
        "/api/sessions/{session_id}/interact",
        response_model=InteractionResponse,
        include_in_schema=False,
    )
    async def interact_legacy(session_id: str, req: InteractionRequest) -> InteractionResponse:
        try:
            return await orchestrator.handle_interaction(session_id, req)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc
        except RunAlreadyCompletedError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post(
        "/api/sessions/{session_id}/reset",
        response_model=InteractionResponse,
        include_in_schema=False,
    )
    async def reset_session_legacy(session_id: str) -> InteractionResponse:
        try:
            return await orchestrator.reset_session(session_id)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Session not found.") from exc

    @app.post("/api/sandbox/execute", response_model=SandboxRunResult, include_in_schema=False)
    async def execute_code_in_sandbox(req: ExecuteCodeRequest) -> SandboxRunResult:
        if cfg.app_env == "production" and cfg.code_execution_mode == "disabled":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Code execution is temporarily unavailable pending isolated runner deployment.",
            )
        return execute_sandbox_code(req.language, req.code, req.stdin)

    @app.post(
        "/api/sessions/{session_id}/sandbox",
        response_model=SandboxEvaluationResult,
        include_in_schema=False,
    )
    async def evaluate_sandbox_code(
        session_id: str,
        req: SandboxCodeRequest,
    ) -> SandboxEvaluationResult:
        if cfg.app_env == "production" and cfg.code_execution_mode == "disabled":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Code execution is temporarily unavailable pending isolated runner deployment.",
            )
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
