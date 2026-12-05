"""Practice problem discovery, submission evaluation, hints, and explanation service."""

from __future__ import annotations

import math
import uuid

from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.db.models import ProblemModel, SessionModel, SubmissionModel, TestCaseModel, TopicModel
from app.providers.base import AIProvider, ProviderError
from app.schemas.common import PaginationMeta
from app.schemas.curriculum import ProblemSummary
from app.schemas.problem import (
    CreateSubmissionRequest,
    ProblemDetail,
    ProblemExample,
    PublicTestCaseResult,
    SubmissionExplainResponse,
    SubmissionHintResponse,
    SubmissionResponse,
)
from app.services.code_execution_service import CodeExecutionService
from app.services.progress_service import ProgressService


class _AIHintPayload(BaseModel):
    hint: str
    focus_area: str = "algorithm logic"


class _AIExplainPayload(BaseModel):
    explanation: str
    detected_issues: list[str] = Field(default_factory=list)
    complexity_feedback: str = ""


class PracticeService:
    """Handles DSA practice problem discovery, hidden-test-safe evaluation, hints, and explanations."""

    def __init__(
        self,
        *,
        code_exec: CodeExecutionService,
        provider: AIProvider,
        progress_service: ProgressService,
    ) -> None:
        self._exec = code_exec
        self._provider = provider
        self._progress = progress_service

    def list_problems(
        self,
        db: Session,
        *,
        topic_id: str | None = None,
        difficulty: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ProblemSummary], PaginationMeta]:
        stmt = select(ProblemModel)
        if topic_id:
            stmt = stmt.where(ProblemModel.topic_id == topic_id)
        if difficulty:
            stmt = stmt.where(ProblemModel.difficulty == difficulty.lower())
        if search and search.strip():
            pat = f"%{search.strip()}%"
            stmt = stmt.where(or_(ProblemModel.title.ilike(pat), ProblemModel.description.ilike(pat)))

        rows = db.scalars(stmt.order_by(ProblemModel.topic_id, ProblemModel.title)).all()
        total = len(rows)
        total_pages = math.ceil(total / page_size) if total else 0
        start = (page - 1) * page_size
        page_rows = rows[start : start + page_size]

        items = [
            ProblemSummary(
                problem_id=r.id,
                topic_id=r.topic_id,
                title=r.title,
                difficulty=r.difficulty,  # type: ignore[arg-type]
                supported_languages=list(r.supported_languages or []),
                tags=list(r.tags or []),
            )
            for r in page_rows
        ]
        return items, PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )

    def get_problem(self, db: Session, problem_id: str) -> ProblemDetail:
        prob = db.get(ProblemModel, problem_id)
        if prob is None:
            raise NotFoundError("Problem", problem_id)

        cases = db.scalars(
            select(TestCaseModel)
            .where(TestCaseModel.problem_id == problem_id)
            .order_by(TestCaseModel.order_index)
        ).all()
        public_count = sum(1 for c in cases if not c.is_hidden)
        hidden_count = sum(1 for c in cases if c.is_hidden)

        return ProblemDetail(
            problem_id=prob.id,
            topic_id=prob.topic_id,
            title=prob.title,
            difficulty=prob.difficulty,  # type: ignore[arg-type]
            description=prob.description,
            constraints=list(prob.constraints or []),
            examples=[ProblemExample.model_validate(e) for e in (prob.examples or [])],
            hints=list(prob.hints or []),
            starter_code=dict(prob.starter_code or {}),
            expected_output_format=prob.expected_output_format,
            supported_languages=list(prob.supported_languages or []),
            function_name=prob.function_name,
            public_test_count=public_count,
            hidden_test_count=hidden_count,
            tags=list(prob.tags or []),
        )

    def submit_solution(
        self,
        db: Session,
        *,
        user_id: str,
        problem_id: str,
        req: CreateSubmissionRequest,
    ) -> SubmissionResponse:
        prob = db.get(ProblemModel, problem_id)
        if prob is None:
            raise NotFoundError("Problem", problem_id)

        if req.session_id:
            sess = db.get(SessionModel, req.session_id)
            if sess is None:
                raise NotFoundError("Session", req.session_id)
            if sess.user_id != user_id:
                raise ForbiddenError("You do not own the referenced session.")

        cases = db.scalars(
            select(TestCaseModel)
            .where(TestCaseModel.problem_id == problem_id)
            .order_by(TestCaseModel.order_index)
        ).all()
        tc_dicts = [
            {
                "input_data": dict(c.input_data or {}),
                "expected_output": c.expected_output,
                "is_hidden": c.is_hidden,
            }
            for c in cases
        ]
        meta = dict(prob.reference_solution or {})
        eval_out = self._exec.evaluate_problem_submission(
            language=req.language,
            code=req.code,
            function_name=prob.function_name,
            param_names=list(meta.get("param_names", [])),
            param_types=dict(meta.get("param_types", {})),
            return_type=str(meta.get("return_type", "int")),
            test_cases=tc_dicts,
        )

        sub = SubmissionModel(
            id=f"sub_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            problem_id=problem_id,
            session_id=req.session_id,
            language=req.language,
            code=req.code,
            status=eval_out["status"],
            passed_count=eval_out["passed_count"],
            total_count=eval_out["total_count"],
            hidden_passed_count=eval_out["hidden_passed_count"],
            hidden_total_count=eval_out["hidden_total_count"],
            public_results=eval_out["public_results"],
            execution_time_ms=eval_out["execution_time_ms"],
            stdout=eval_out["stdout"],
            stderr=eval_out["stderr"],
            error_message=eval_out["error_message"],
        )
        db.add(sub)

        if db.get(TopicModel, prob.topic_id) is not None:
            prog = self._progress.get_or_create_topic_progress(
                db, user_id=user_id, topic_id=prob.topic_id
            )
            if eval_out["status"] != "evaluation_unavailable":
                prog.problems_attempted += 1
                if eval_out["status"] == "accepted":
                    prog.problems_solved += 1
            self._progress.record_event(
                db,
                user_id=user_id,
                topic_id=prob.topic_id,
                session_id=req.session_id,
                event_type="problem_submitted",
                event_data={
                    "problem_id": problem_id,
                    "submission_id": sub.id,
                    "status": eval_out["status"],
                    "passed": eval_out["passed_count"],
                    "total": eval_out["total_count"],
                },
            )
            self._progress.recompute_mastery(db, user_id=user_id, topic_id=prob.topic_id)

        db.commit()
        db.refresh(sub)
        return self._to_submission_response(sub)

    def get_submission(
        self,
        db: Session,
        *,
        user_id: str,
        submission_id: str,
    ) -> SubmissionResponse:
        sub = self._get_owned_submission(db, user_id, submission_id)
        return self._to_submission_response(sub)

    async def get_submission_hint(
        self,
        db: Session,
        *,
        user_id: str,
        submission_id: str,
    ) -> SubmissionHintResponse:
        sub = self._get_owned_submission(db, user_id, submission_id)
        prob = db.get(ProblemModel, sub.problem_id)
        assert prob is not None

        if sub.hint_cache:
            return SubmissionHintResponse(
                submission_id=sub.id,
                problem_id=prob.id,
                hint=sub.hint_cache,
                focus_area="Targeted next step",
                is_fallback=False,
            )

        sys_prompt = (
            "You are a patient DSA instructor providing ONE targeted hint on a learner's code submission.\n"
            "STRICT RULES: Never reveal full working solution code, and never reveal hidden test inputs/outputs.\n"
            f"Problem: {prob.title}\nDescription: {prob.description}\nConstraints: {prob.constraints}\n"
            "Return JSON matching _AIHintPayload."
        )
        usr_prompt = (
            f"Language: {sub.language}\nStatus: {sub.status} ({sub.passed_count}/{sub.total_count} passed)\n"
            f"Stderr/Error: {sub.stderr or sub.error_message or 'None'}\n"
            f"Public results: {sub.public_results}\n"
            f"Code:\n{sub.code}"
        )

        is_fallback = False
        try:
            out = await self._provider.generate_structured(
                system_prompt=sys_prompt,
                user_prompt=usr_prompt,
                response_model=_AIHintPayload,
                temperature=0.25,
            )
            hint_text = out.hint
            focus = out.focus_area
        except (ProviderError, NotImplementedError):
            is_fallback = True
            hint_text, focus = self._fallback_hint(prob, sub)

        sub.hint_cache = hint_text
        db.commit()
        return SubmissionHintResponse(
            submission_id=sub.id,
            problem_id=prob.id,
            hint=hint_text,
            focus_area=focus,
            is_fallback=is_fallback,
        )

    async def explain_submission(
        self,
        db: Session,
        *,
        user_id: str,
        submission_id: str,
    ) -> SubmissionExplainResponse:
        sub = self._get_owned_submission(db, user_id, submission_id)
        prob = db.get(ProblemModel, sub.problem_id)
        assert prob is not None

        sys_prompt = (
            "You are a patient DSA code reviewer explaining what a learner's submission currently does, "
            "why it passes or fails, and its time/space complexity.\n"
            "Never expose hidden test case inputs.\n"
            f"Problem: {prob.title}\nDescription: {prob.description}\n"
            "Return JSON matching _AIExplainPayload."
        )
        usr_prompt = (
            f"Language: {sub.language}\nStatus: {sub.status} ({sub.passed_count}/{sub.total_count})\n"
            f"Error: {sub.stderr or sub.error_message or 'None'}\n"
            f"Code:\n{sub.code}"
        )

        is_fallback = False
        try:
            out = await self._provider.generate_structured(
                system_prompt=sys_prompt,
                user_prompt=usr_prompt,
                response_model=_AIExplainPayload,
                temperature=0.2,
            )
            expl = out.explanation
            issues = out.detected_issues
            comp = out.complexity_feedback
        except (ProviderError, NotImplementedError):
            is_fallback = True
            expl, issues, comp = self._fallback_explain(prob, sub)

        sub.explanation_cache = expl
        db.commit()
        return SubmissionExplainResponse(
            submission_id=sub.id,
            problem_id=prob.id,
            explanation=expl,
            detected_issues=issues,
            complexity_feedback=comp,
            is_fallback=is_fallback,
        )

    def _fallback_hint(self, prob: ProblemModel, sub: SubmissionModel) -> tuple[str, str]:
        if sub.status == "accepted":
            msg = (
                "Your submission passes all public and hidden test cases! Double-check whether your solution meets "
                "optimal time and auxiliary space bounds."
            )
            return msg, "complexity optimization"
        if sub.status in {"compilation_error", "runtime_error"}:
            msg = (
                f"Fix the {sub.status.replace('_', ' ')} first: verify function name `{prob.function_name}`, "
                "parameter types, and empty-input boundary checks."
            )
            return msg, "syntax and runtime guards"
        if sub.status == "time_limit_exceeded":
            msg = (
                "Your code timed out—check loop bounds (`low = mid + 1`, `high = mid - 1`) to avoid infinite loops "
                "or reduce nested O(n^2) loops."
            )
            return msg, "loop termination & asymptotic efficiency"
        hints = list(prob.hints or [])
        return (
            hints[0] if hints else "Trace your function on the first public example and an empty/single-element edge case.",
            "edge cases & invariant transitions",
        )

    def _fallback_explain(
        self, prob: ProblemModel, sub: SubmissionModel
    ) -> tuple[str, list[str], str]:
        issues: list[str] = []
        if sub.status == "accepted":
            expl = f"Your {sub.language} implementation of `{prob.function_name}` passed all {sub.total_count} test cases."
        elif sub.status == "evaluation_unavailable":
            expl = "Automated sandbox execution is currently unavailable; review your logic manually against the public examples."
            issues.append("Execution sandbox unavailable")
        else:
            expl = (
                f"Your {sub.language} submission returned status `{sub.status}` "
                f"({sub.passed_count}/{sub.total_count} tests passed)."
            )
            if sub.error_message:
                issues.append(sub.error_message[:200])
            if sub.hidden_passed_count < sub.hidden_total_count:
                issues.append("Failed one or more hidden boundary/edge cases (e.g., empty, single-element, or negative values).")
        return expl, issues, "Verify your loop and recursion depth against problem constraints."

    def _get_owned_submission(
        self, db: Session, user_id: str, submission_id: str
    ) -> SubmissionModel:
        sub = db.get(SubmissionModel, submission_id)
        if sub is None:
            raise NotFoundError("Submission", submission_id)
        if sub.user_id != user_id:
            raise ForbiddenError("You do not have access to another user's submission.")
        return sub

    def _to_submission_response(self, sub: SubmissionModel) -> SubmissionResponse:
        return SubmissionResponse(
            submission_id=sub.id,
            problem_id=sub.problem_id,
            user_id=sub.user_id,
            session_id=sub.session_id,
            language=sub.language,
            status=sub.status,  # type: ignore[arg-type]
            passed_count=sub.passed_count,
            total_count=sub.total_count,
            hidden_passed_count=sub.hidden_passed_count,
            hidden_total_count=sub.hidden_total_count,
            public_results=[
                PublicTestCaseResult.model_validate(r) for r in (sub.public_results or [])
            ],
            execution_time_ms=sub.execution_time_ms,
            stdout=sub.stdout,
            stderr=sub.stderr,
            error_message=sub.error_message,
            created_at=sub.created_at,
        )
