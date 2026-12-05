"""Central Learning Orchestrator coordinating assessment, policy, tutoring, and visualization."""

from __future__ import annotations

from app.contracts.assessment import AssessmentClassification, AssessmentResult
from app.contracts.session import (
    CreateSessionRequest,
    InteractionRequest,
    InteractionResponse,
    RunStatus,
    SessionState,
    TurnRecord,
)
from app.contracts.tutor import TutorAction
from app.engines.assessment import AssessmentEngine
from app.engines.guard import InputGuard
from app.engines.tutor import TutorEngine
from app.engines.visualization_planner import VisualizationPlanner
from app.modules.dsa_catalog.custom import create_custom_dsa_module
from app.modules.registry import ModuleRegistry
from app.policy.engine import RunAlreadyCompletedError, TutoringPolicyEngine
from app.sessions.store import InMemorySessionStore


class LearningOrchestrator:
    """Coordinates every learner interaction without bypassing deterministic policy."""

    def __init__(
        self,
        *,
        registry: ModuleRegistry,
        store: InMemorySessionStore,
        guard: InputGuard,
        assessment_engine: AssessmentEngine,
        policy_engine: TutoringPolicyEngine,
        tutor_engine: TutorEngine,
        viz_planner: VisualizationPlanner,
    ) -> None:
        self._registry = registry
        self._store = store
        self._guard = guard
        self._assessment = assessment_engine
        self._policy = policy_engine
        self._tutor = tutor_engine
        self._viz = viz_planner

    async def start_session(self, req: CreateSessionRequest | None = None) -> InteractionResponse:
        if req and req.custom_question and req.custom_question.strip():
            module = create_custom_dsa_module(req.custom_question, req.custom_topic)
            self._registry.register(module, curated=False)
        elif req and req.module_id:
            module = self._registry.get(req.module_id)
        else:
            module = self._registry.get_active()

        card = module.get_concept_card()
        session = await self._store.create_session(module.module_id)
        viz = self._viz.build_initial_spec(module)
        session.visualization = viz
        await self._store.save_session(session)
        return self._to_response(
            session=session,
            module_problem=module.get_public_problem_payload(),
            action=TutorAction.ASK_CLARIFICATION,
            hint_number=None,
            tutor_message=(
                f"Lesson: {card.title} ({card.category})\n"
                f"{card.learning_objective}\n\n"
                f"Challenge: {card.practice_problem.prompt}\n\n"
                "Try walking through your reasoning step-by-step below — or if you're unsure where to start, "
                "just say \"I don't know\" (or click \"Teach Me This Step\") and I'll walk you through Step 1!"
            ),
            is_fallback=False,
            is_initial=True,
        )

    async def get_session_view(self, session_id: str) -> InteractionResponse:
        session = await self._store.get_session(session_id)
        module = self._registry.get(session.module_id)
        card = module.get_concept_card()
        if session.visualization is None:
            session.visualization = self._viz.build_initial_spec(module)

        last_turn = session.history[-1] if session.history else None
        return InteractionResponse(
            session_id=session.session_id,
            module_id=session.module_id,
            run_status=session.run_status,
            turns_used=session.turns_used,
            max_turns=session.max_turns,
            turns_remaining=max(0, session.max_turns - session.turns_used),
            hints_used=session.hints_used,
            max_hints=session.max_hints,
            hints_remaining=max(0, session.max_hints - session.hints_used),
            clarification_used=session.clarification_used,
            max_clarifications=session.max_clarifications,
            solution_revealed=session.solution_revealed,
            action=last_turn.action if last_turn else TutorAction.REDIRECT,
            hint_number=last_turn.hint_number if last_turn else None,
            tutor_message=(
                last_turn.tutor_message
                if last_turn
                else f"Explain step by step how {card.title} solves the problem."
            ),
            worked_solution=session.worked_solution,
            understanding_level=session.understanding_level,
            summary=session.summary,
            visualization=session.visualization,
            history=session.history,
            problem=module.get_public_problem_payload(),
            provider_status="fallback_active" if (last_turn and last_turn.is_fallback) else "live",
            is_fallback=bool(last_turn and last_turn.is_fallback),
            fallback_notice=(
                "Primary AI provider unavailable; transparent emergency fallback active."
                if (last_turn and last_turn.is_fallback)
                else None
            ),
        )

    async def reset_session(self, session_id: str) -> InteractionResponse:
        existing = await self._store.get_session(session_id)
        module = self._registry.get(existing.module_id)
        card = module.get_concept_card()
        session = await self._store.reset_session(session_id, module.module_id)
        session.visualization = self._viz.build_initial_spec(module)
        await self._store.save_session(session)
        return self._to_response(
            session=session,
            module_problem=module.get_public_problem_payload(),
            action=TutorAction.REDIRECT,
            hint_number=None,
            tutor_message=(
                f"Fresh Run Started — {card.title}\n"
                f"{card.learning_objective}\n\n"
                "Explain your trace below, or click \"Teach Me This Step\" if you'd like me to teach Step 1!"
            ),
            is_fallback=False,
            is_initial=True,
        )

    async def handle_interaction(
        self,
        session_id: str,
        request: InteractionRequest,
    ) -> InteractionResponse:
        lock = await self._store.get_lock(session_id)
        async with lock:
            session = await self._store.get_session(session_id)
            if request.request_id and request.request_id in session.processed_request_ids:
                return InteractionResponse.model_validate(
                    session.processed_request_ids[request.request_id]
                )

            if session.run_status == RunStatus.COMPLETED or session.turns_used >= session.max_turns:
                raise RunAlreadyCompletedError(
                    "This learning run is already complete. Start a new run to try again."
                )

            module = self._registry.get(session.module_id)
            card = module.get_concept_card()

            pre_class = self._guard.classify_pre_ai(request.message, request.action)
            assess_fallback = False
            if pre_class is not None:
                assessment = self._build_guard_assessment(pre_class, card.title)
            else:
                assessment, assess_fallback = await self._assessment.evaluate(
                    learner_message=request.message,
                    session=session,
                    module=module,
                )

            decision = self._policy.decide(session, assessment.classification)

            tutor_resp, tutor_fallback = await self._tutor.generate_response(
                learner_message=request.message,
                session=session,
                assessment=assessment,
                decision=decision,
                card=card,
            )
            is_fallback = assess_fallback or tutor_fallback

            viz_spec = self._viz.plan_for_decision(decision, module)

            session.turns_used = decision.next_turn_number
            session.hints_used = decision.next_hints_used
            session.clarification_used = decision.next_clarification_used
            session.solution_revealed = decision.solution_revealed
            session.run_status = (
                RunStatus.COMPLETED if decision.run_completed else RunStatus.ACTIVE
            )
            session.understanding_level = decision.understanding_level
            session.summary = tutor_resp.summary
            session.worked_solution = tutor_resp.worked_solution
            session.visualization = viz_spec

            for m in assessment.misconceptions:
                if m.code not in session.misconceptions_observed:
                    session.misconceptions_observed.append(m.code)
            session.missing_criteria = list(assessment.missing_elements)

            turn_record = TurnRecord(
                turn_number=decision.next_turn_number,
                learner_message=(
                    "[Clicked Show Solution]"
                    if request.action == "show_solution" and not request.message.strip()
                    else request.message
                ),
                action=decision.action,
                hint_number=decision.hint_number,
                tutor_message=tutor_resp.message,
                worked_solution=tutor_resp.worked_solution,
                assessment=assessment,
                is_fallback=is_fallback,
            )
            session.history.append(turn_record)

            response = self._to_response(
                session=session,
                module_problem=module.get_public_problem_payload(),
                action=decision.action,
                hint_number=decision.hint_number,
                tutor_message=tutor_resp.message,
                is_fallback=is_fallback,
                is_initial=False,
            )

            if request.request_id:
                session.processed_request_ids[request.request_id] = response.model_dump()

            await self._store.save_session(session)
            return response

    def _build_guard_assessment(
        self,
        classification: AssessmentClassification,
        title: str,
    ) -> AssessmentResult:
        reasons = {
            AssessmentClassification.EMPTY: "Empty submission.",
            AssessmentClassification.PROMPT_INJECTION: "Prompt-injection attempt detected and blocked.",
            AssessmentClassification.SHOW_SOLUTION: "Learner explicitly requested the worked solution.",
        }
        return AssessmentResult(
            classification=classification,
            is_correct=False,
            completeness_score=0.0,
            conceptual_understanding_score=0.0,
            confidence=1.0,
            reasoning_summary=reasons.get(classification, f"Classified as {classification.value}"),
            missing_elements=(
                [f"complete {title} trace"]
                if classification == AssessmentClassification.SHOW_SOLUTION
                else []
            ),
        )

    def _to_response(
        self,
        *,
        session: SessionState,
        module_problem: dict,
        action: TutorAction,
        hint_number: int | None,
        tutor_message: str,
        is_fallback: bool,
        is_initial: bool,
    ) -> InteractionResponse:
        assert session.visualization is not None
        return InteractionResponse(
            session_id=session.session_id,
            module_id=session.module_id,
            run_status=session.run_status,
            turns_used=session.turns_used,
            max_turns=session.max_turns,
            turns_remaining=max(0, session.max_turns - session.turns_used),
            hints_used=session.hints_used,
            max_hints=session.max_hints,
            hints_remaining=max(0, session.max_hints - session.hints_used),
            clarification_used=session.clarification_used,
            max_clarifications=session.max_clarifications,
            solution_revealed=session.solution_revealed,
            action=action,
            hint_number=hint_number,
            tutor_message=tutor_message,
            worked_solution=session.worked_solution,
            understanding_level=session.understanding_level,
            summary=session.summary,
            visualization=session.visualization,
            history=session.history,
            problem=module_problem,
            provider_status="fallback_active" if is_fallback else "live",
            is_fallback=is_fallback,
            fallback_notice=(
                "Primary AI provider unavailable; transparent emergency fallback active."
                if is_fallback and not is_initial
                else None
            ),
        )
