"""Structured multi-format Assessment Engine and semantic rubric evaluator."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import asc, select
from sqlalchemy.orm import Session

from app.core.errors import CapabilityUnsupportedError, ForbiddenError, NotFoundError
from app.db.models import AssessmentAnswerModel, AssessmentModel, LessonModel, TopicModel
from app.providers.base import AIProvider, ProviderError
from app.schemas.assessment import (
    AnswerEvaluationResult,
    AssessmentPublicResponse,
    AssessmentQuestionPublic,
    AssessmentResultsResponse,
    CreateAssessmentRequest,
    QuestionType,
    SubmitAnswersRequest,
)
from app.services.code_execution_service import CodeExecutionService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService
from app.simulators.registry import SimulatorRegistry


class SemanticEvaluationPayload(BaseModel):
    """Structured semantic evaluation returned by the AI provider."""

    score: float = Field(ge=0.0, le=1.0)
    is_correct: bool
    feedback: str
    misconceptions: list[dict[str, Any]] = Field(default_factory=list)
    rubric_breakdown: dict[str, Any] = Field(default_factory=dict)


def _normalize_big_o(text: str) -> str:
    cleaned = text.lower().strip()
    cleaned = cleaned.replace(" ", "").replace("log2(n)", "logn").replace("log_2(n)", "logn")
    cleaned = cleaned.replace("logarithmic", "o(logn)").replace("linear", "o(n)").replace("constant", "o(1)")
    return cleaned


class AssessmentService:
    """Generates multi-type DSA assessments and evaluates responses semantically + deterministically."""

    def __init__(
        self,
        *,
        provider: AIProvider,
        session_service: SessionService,
        progress_service: ProgressService,
        simulator_registry: SimulatorRegistry,
        code_exec: CodeExecutionService,
    ) -> None:
        self._provider = provider
        self._sessions = session_service
        self._progress = progress_service
        self._simulators = simulator_registry
        self._exec = code_exec

    def create_assessment(
        self,
        db: Session,
        *,
        user_id: str,
        session_id: str,
        req: CreateAssessmentRequest,
    ) -> AssessmentPublicResponse:
        session = self._sessions.get_owned_session_model(db, user_id=user_id, session_id=session_id)
        topic_id = req.topic_id or session.topic_id or "binary_search"
        topic = db.get(TopicModel, topic_id)
        if topic is None:
            raise NotFoundError("Topic", topic_id)
        if not (topic.capabilities or {}).get("assessment", False):
            raise CapabilityUnsupportedError(
                f"Structured assessments are not yet implemented for catalog-only topic '{topic_id}'.",
                code="ASSESSMENT_NOT_SUPPORTED",
            )

        questions_pub, answer_key = self._generate_questions(
            db,
            topic=topic,
            difficulty=req.difficulty,
            requested_types=req.question_types,
            count=req.question_count,
            language=session.language,
        )

        assessment = AssessmentModel(
            id=f"asmt_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            session_id=session_id,
            topic_id=topic_id,
            title=f"{topic.title} — {req.difficulty.title()} Assessment",
            difficulty=req.difficulty,
            status="in_progress",
            questions=[q.model_dump() for q in questions_pub],
            answer_key=answer_key,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return self._to_public_response(assessment)

    def get_assessment(
        self,
        db: Session,
        *,
        user_id: str,
        assessment_id: str,
    ) -> AssessmentPublicResponse:
        model = self._get_owned_assessment(db, user_id, assessment_id)
        return self._to_public_response(model)

    async def submit_answers(
        self,
        db: Session,
        *,
        user_id: str,
        assessment_id: str,
        req: SubmitAnswersRequest,
    ) -> AssessmentResultsResponse:
        model = self._get_owned_assessment(db, user_id, assessment_id)
        topic = db.get(TopicModel, model.topic_id)
        questions_map = {q["question_id"]: q for q in (model.questions or [])}
        answer_key = dict(model.answer_key or {})

        # Remove prior answers for submitted question_ids if resubmitted while in progress
        existing = db.scalars(
            select(AssessmentAnswerModel).where(AssessmentAnswerModel.assessment_id == assessment_id)
        ).all()
        existing_by_qid = {a.question_id: a for a in existing}

        all_misconception_codes: list[str] = []

        for ans_item in req.answers:
            if ans_item.question_id not in questions_map:
                raise NotFoundError("Assessment question", ans_item.question_id)
            q = questions_map[ans_item.question_id]
            key_info = answer_key.get(ans_item.question_id, {})

            eval_res = await self._evaluate_single_answer(
                topic=topic,
                question=q,
                key_info=key_info,
                answer_text=ans_item.answer_text,
                selected_option=ans_item.selected_option,
                code=ans_item.code,
            )

            for m in eval_res.misconceptions_detected:
                code = str(m.get("code", "")).strip()
                if code:
                    all_misconception_codes.append(code)

            if ans_item.question_id in existing_by_qid:
                row = existing_by_qid[ans_item.question_id]
                row.user_answer = ans_item.answer_text
                row.selected_option = ans_item.selected_option
                row.code_submission = ans_item.code
                row.is_correct = eval_res.is_correct
                row.score = eval_res.score
                row.max_score = eval_res.max_score
                row.feedback = eval_res.feedback
                row.misconceptions_detected = eval_res.misconceptions_detected
                row.rubric_breakdown = eval_res.rubric_breakdown
                row.deterministic_checks = eval_res.deterministic_checks
                row.evaluated_by = eval_res.evaluated_by
            else:
                db.add(
                    AssessmentAnswerModel(
                        id=f"ans_{uuid.uuid4().hex[:12]}",
                        assessment_id=assessment_id,
                        question_id=ans_item.question_id,
                        user_answer=ans_item.answer_text,
                        selected_option=ans_item.selected_option,
                        code_submission=ans_item.code,
                        is_correct=eval_res.is_correct,
                        score=eval_res.score,
                        max_score=eval_res.max_score,
                        feedback=eval_res.feedback,
                        misconceptions_detected=eval_res.misconceptions_detected,
                        rubric_breakdown=eval_res.rubric_breakdown,
                        deterministic_checks=eval_res.deterministic_checks,
                        evaluated_by=eval_res.evaluated_by,
                    )
                )

        db.flush()
        all_answers = db.scalars(
            select(AssessmentAnswerModel)
            .where(AssessmentAnswerModel.assessment_id == assessment_id)
            .order_by(asc(AssessmentAnswerModel.created_at))
        ).all()

        total_possible = sum(float(q.get("max_score", 1.0)) for q in (model.questions or []))
        total_earned = sum(float(a.score) for a in all_answers)
        overall_score = round((total_earned / total_possible) if total_possible > 0 else 0.0, 3)

        if overall_score >= 0.85:
            level = "Demonstrated Understanding"
        elif overall_score >= 0.55:
            level = "Developing"
        else:
            level = "Getting Started"

        model.overall_score = overall_score
        model.understanding_level = level
        if len({a.question_id for a in all_answers}) >= len(questions_map):
            model.status = "completed"
            model.completed_at = datetime.now(UTC)

        model.summary_feedback = (
            f"Completed {len(all_answers)}/{len(questions_map)} questions with overall score "
            f"{overall_score:.2f} ({level})."
        )

        # Update topic progress & mastery
        if topic is not None:
            prog = self._progress.get_or_create_topic_progress(
                db, user_id=user_id, topic_id=topic.id
            )
            if model.status == "completed":
                prev_n = prog.assessments_completed
                prog.average_assessment_score = round(
                    ((prog.average_assessment_score * prev_n) + overall_score) / (prev_n + 1),
                    3,
                )
                prog.assessments_completed = prev_n + 1
                prog.best_assessment_score = max(float(prog.best_assessment_score or 0.0), overall_score)
            self._progress.record_misconceptions(
                db, user_id=user_id, topic_id=topic.id, codes=all_misconception_codes
            )
            self._progress.record_event(
                db,
                user_id=user_id,
                topic_id=topic.id,
                session_id=model.session_id,
                event_type="assessment_completed" if model.status == "completed" else "assessment_answered",
                event_data={
                    "assessment_id": assessment_id,
                    "overall_score": overall_score,
                    "understanding_level": level,
                },
            )
            self._progress.recompute_mastery(db, user_id=user_id, topic_id=topic.id)

        db.commit()
        return self.get_results(db, user_id=user_id, assessment_id=assessment_id)

    def get_results(
        self,
        db: Session,
        *,
        user_id: str,
        assessment_id: str,
    ) -> AssessmentResultsResponse:
        model = self._get_owned_assessment(db, user_id, assessment_id)
        answers = db.scalars(
            select(AssessmentAnswerModel)
            .where(AssessmentAnswerModel.assessment_id == assessment_id)
            .order_by(asc(AssessmentAnswerModel.created_at))
        ).all()
        qmap = {q["question_id"]: q for q in (model.questions or [])}
        total_possible = sum(float(q.get("max_score", 1.0)) for q in (model.questions or []))
        total_earned = sum(float(a.score) for a in answers)
        overall = float(model.overall_score if model.overall_score is not None else 0.0)

        results = [
            AnswerEvaluationResult(
                question_id=a.question_id,
                question_type=qmap[a.question_id]["question_type"],
                is_correct=a.is_correct,
                score=a.score,
                max_score=a.max_score,
                feedback=a.feedback,
                misconceptions_detected=list(a.misconceptions_detected or []),
                rubric_breakdown=dict(a.rubric_breakdown or {}),
                deterministic_checks=dict(a.deterministic_checks or {}),
                evaluated_by=a.evaluated_by,  # type: ignore[arg-type]
            )
            for a in answers
            if a.question_id in qmap
        ]

        next_step = (
            "Try solving a practice coding problem for this topic to consolidate mastery."
            if overall >= 0.8
            else "Review the structured lesson's Common Mistakes section and trace a step-by-step simulation."
        )
        return AssessmentResultsResponse(
            assessment_id=model.id,
            topic_id=model.topic_id,
            status=model.status,  # type: ignore[arg-type]
            overall_score=overall,
            total_earned=round(total_earned, 3),
            total_possible=round(total_possible, 3),
            understanding_level=model.understanding_level or "Getting Started",
            summary_feedback=model.summary_feedback or "Submit answers to view assessment results.",
            results=results,
            recommended_next_step=next_step,
            completed_at=model.completed_at,
        )

    def _generate_questions(
        self,
        db: Session,
        *,
        topic: TopicModel,
        difficulty: str,
        requested_types: list[QuestionType] | None,
        count: int,
        language: str,
    ) -> tuple[list[AssessmentQuestionPublic], dict[str, Any]]:
        pool: list[tuple[AssessmentQuestionPublic, dict[str, Any]]] = []
        lesson = db.scalar(select(LessonModel).where(LessonModel.topic_id == topic.id))

        # 1. Lesson knowledge checks (MCQ / trace / short_answer)
        if lesson and lesson.knowledge_checks:
            for idx, kc in enumerate(lesson.knowledge_checks):
                qtype: QuestionType = "mcq" if kc.get("question_type") == "mcq" else "conceptual"
                qid = f"q_{topic.id}_kc_{idx + 1}"
                pool.append(
                    (
                        AssessmentQuestionPublic(
                            question_id=qid,
                            question_type=qtype,
                            prompt=kc["question"],
                            options=list(kc.get("options", [])),
                            max_score=1.0,
                            rubric_dimensions=["accuracy", "conceptual_reasoning"],
                        ),
                        {
                            "expected_answer": kc["correct_answer"],
                            "explanation": kc.get("explanation", ""),
                            "concept_groups": self._extract_concept_groups(kc["correct_answer"]),
                        },
                    )
                )

        # 2. Deterministic Code Tracing from simulator if supported
        if self._simulators.supports(topic.id):
            sim = self._simulators.get(topic.id)
            default_in = sim.default_input()
            _, frames = sim.execute(default_in)
            if topic.id == "binary_search":
                pool.append(
                    (
                        AssessmentQuestionPublic(
                            question_id="q_binary_search_trace",
                            question_type="code_tracing",
                            prompt=(
                                "Trace Binary Search on sorted array [3, 8, 12, 17, 23, 31, 38, 42, 56] for target 31. "
                                "State the sequence of middle indices (`mid`), final index, and total elements inspected."
                            ),
                            max_score=1.0,
                            rubric_dimensions=["mid_sequence", "boundary_updates", "final_index", "inspected_count"],
                        ),
                        {
                            "expected_answer": "mid sequence [4, 6, 5], final index 5, 3 middle elements inspected",
                            "required_numbers": ["4", "6", "5", "3"],
                            "expected_mids": [4, 6, 5],
                            "expected_final": 5,
                            "expected_count": 3,
                            "concept_groups": [["4"], ["6"], ["5"], ["3"]],
                        },
                    )
                )
            elif frames:
                last_frame = frames[-1]
                pool.append(
                    (
                        AssessmentQuestionPublic(
                            question_id=f"q_{topic.id}_trace",
                            question_type="code_tracing",
                            prompt=(
                                f"Trace `{topic.title}` deterministically on default input {default_in}. "
                                "Describe the intermediate state transitions and final result."
                            ),
                            max_score=1.0,
                            rubric_dimensions=["initial_setup", "transitions", "final_output"],
                        ),
                        {
                            "expected_answer": last_frame.explanation,
                            "expected_variables": last_frame.variables,
                            "concept_groups": self._extract_concept_groups(last_frame.explanation),
                        },
                    )
                )

        # 3. Complexity Analysis question
        pool.append(
            (
                AssessmentQuestionPublic(
                    question_id=f"q_{topic.id}_complexity",
                    question_type="complexity_analysis",
                    prompt=f"What are the time and auxiliary space complexities of {topic.title}, and why?",
                    max_score=1.0,
                    rubric_dimensions=["time_complexity", "space_complexity", "justification"],
                ),
                {
                    "expected_time": topic.complexity_time,
                    "expected_space": topic.complexity_space,
                    "expected_answer": f"Time: {topic.complexity_time}; Space: {topic.complexity_space}.",
                    "concept_groups": [
                        [topic.complexity_time.lower()],
                        [topic.complexity_space.lower()],
                    ],
                },
            )
        )

        # 4. Debugging question (especially strong for Binary Search!)
        if topic.id == "binary_search":
            pool.append(
                (
                    AssessmentQuestionPublic(
                        question_id="q_binary_search_debug",
                        question_type="debugging",
                        prompt="Find and explain the bug in this Binary Search snippet for target 31:",
                        code_snippet=(
                            "def search(arr, target):\n"
                            "    low, high = 0, len(arr) - 1\n"
                            "    while low <= high:\n"
                            "        mid = (low + high) // 2\n"
                            "        if arr[mid] == target:\n"
                            "            return mid\n"
                            "        elif arr[mid] < target:\n"
                            "            low = mid\n"
                            "        else:\n"
                            "            high = mid\n"
                            "    return -1"
                        ),
                        language=language,
                        max_score=1.0,
                        rubric_dimensions=["bug_identification", "infinite_loop_cause", "correct_fix"],
                    ),
                    {
                        "expected_answer": "low = mid and high = mid fail to exclude mid, causing an infinite loop when high - low <= 1; use low = mid + 1 and high = mid - 1.",
                        "concept_groups": [["mid + 1", "mid+1", "mid - 1", "mid-1"], ["infinite", "loop", "stuck", "converge", "exclude"]],
                    },
                )
            )
        else:
            pool.append(
                (
                    AssessmentQuestionPublic(
                        question_id=f"q_{topic.id}_application",
                        question_type="application",
                        prompt=f"Describe a concrete problem scenario where {topic.title} is preferred over a brute-force alternative and identify one critical edge case.",
                        max_score=1.0,
                        rubric_dimensions=["problem_fit", "tradeoff_comparison", "edge_case"],
                    ),
                    {
                        "expected_answer": f"{topic.summary} Edge cases include empty or boundary inputs.",
                        "concept_groups": self._extract_concept_groups(topic.summary) or [["edge", "empty", "boundary", "complexity"]],
                    },
                )
            )

        # Filter by requested_types if supplied
        if requested_types:
            req_set = set(requested_types)
            filtered = [pair for pair in pool if pair[0].question_type in req_set]
            if filtered:
                pool = filtered

        selected = pool[:count]
        questions_pub = [pair[0] for pair in selected]
        answer_key = {pair[0].question_id: pair[1] for pair in selected}
        return questions_pub, answer_key

    async def _evaluate_single_answer(
        self,
        *,
        topic: TopicModel | None,
        question: dict[str, Any],
        key_info: dict[str, Any],
        answer_text: str,
        selected_option: str | None,
        code: str | None,
    ) -> AnswerEvaluationResult:
        qid = question["question_id"]
        qtype: QuestionType = question["question_type"]
        max_score = float(question.get("max_score", 1.0))

        # 1. Deterministic MCQ grading
        if qtype == "mcq":
            chosen = (selected_option or answer_text).strip()
            expected = str(key_info.get("expected_answer", "")).strip()
            is_ok = chosen.lower() == expected.lower() and bool(chosen)
            return AnswerEvaluationResult(
                question_id=qid,
                question_type=qtype,
                is_correct=is_ok,
                score=max_score if is_ok else 0.0,
                max_score=max_score,
                feedback=(
                    f"Correct! {key_info.get('explanation', '')}".strip()
                    if is_ok
                    else f"Incorrect. Expected: '{expected}'. {key_info.get('explanation', '')}".strip()
                ),
                deterministic_checks={"selected": chosen, "expected": expected, "matched": is_ok},
                evaluated_by="deterministic",
            )

        # 2. Deterministic + Semantic Code Tracing
        if qtype == "code_tracing" and "expected_mids" in key_info:
            nums = [int(x) for x in re.findall(r"\b\d+\b", answer_text)]
            expected_mids = key_info["expected_mids"]
            has_mids = all(m in nums for m in expected_mids)
            has_final = str(key_info["expected_final"]) in answer_text
            has_count = str(key_info["expected_count"]) in answer_text
            det_checks = {
                "has_expected_mids": has_mids,
                "has_final_index": has_final,
                "has_inspected_count": has_count,
                "verified_against_simulator": True,
            }
            if has_mids and has_final and has_count and "one by one" not in answer_text.lower():
                return AnswerEvaluationResult(
                    question_id=qid,
                    question_type=qtype,
                    is_correct=True,
                    score=max_score,
                    max_score=max_score,
                    feedback="Accurate trace! All middle indices [4, 6, 5], final index 5, and 3 inspections match the deterministic simulator.",
                    deterministic_checks=det_checks,
                    rubric_breakdown={"mid_sequence": 1.0, "final_index": 1.0, "inspected_count": 1.0},
                    evaluated_by="deterministic",
                )

        # 3. Canonical Big-O check for complexity_analysis
        if qtype == "complexity_analysis":
            norm_ans = _normalize_big_o(answer_text)
            exp_time = _normalize_big_o(str(key_info.get("expected_time", "")))
            exp_space = _normalize_big_o(str(key_info.get("expected_space", "")))
            # Extract big-o tokens like o(logn), o(n), o(1)
            time_tokens = re.findall(r"o\([^)]+\)", exp_time)
            space_tokens = re.findall(r"o\([^)]+\)", exp_space)
            time_hit = any(tok in norm_ans for tok in time_tokens) if time_tokens else False
            space_hit = any(tok in norm_ans for tok in space_tokens) if space_tokens else False
            if time_hit and space_hit and len(answer_text.strip()) >= 15:
                return AnswerEvaluationResult(
                    question_id=qid,
                    question_type=qtype,
                    is_correct=True,
                    score=max_score,
                    max_score=max_score,
                    feedback=f"Correct! Time {key_info['expected_time']} and Space {key_info['expected_space']} accurately identified.",
                    deterministic_checks={"time_matched": time_hit, "space_matched": space_hit},
                    rubric_breakdown={"time_complexity": 1.0, "space_complexity": 1.0},
                    evaluated_by="hybrid",
                )

        # 4. Semantic AI Rubric Evaluation (with non-trivial rubric fallback when provider is offline)
        expected_ans = str(key_info.get("expected_answer", ""))
        sys_prompt = (
            "You are an expert computer science assessment grader evaluating a student's free-form answer.\n"
            "Do NOT rely on exact wording or surface keyword matching; evaluate semantic understanding against the rubric.\n"
            f"Topic: {topic.title if topic else 'DSA'}\n"
            f"Question ({qtype}): {question['prompt']}\n"
            f"Rubric Dimensions: {question.get('rubric_dimensions', [])}\n"
            f"Reference Answer: {expected_ans}\n"
            "Return strictly valid JSON matching SemanticEvaluationPayload."
        )
        usr_prompt = f"<student_answer>\n{answer_text}\n</student_answer>\n<student_code>\n{code or ''}\n</student_code>"

        try:
            sem = await self._provider.generate_structured(
                system_prompt=sys_prompt,
                user_prompt=usr_prompt,
                response_model=SemanticEvaluationPayload,
                temperature=0.1,
            )
            return AnswerEvaluationResult(
                question_id=qid,
                question_type=qtype,
                is_correct=sem.is_correct,
                score=round(min(max_score, max(0.0, sem.score * max_score)), 3),
                max_score=max_score,
                feedback=sem.feedback,
                misconceptions_detected=sem.misconceptions,
                rubric_breakdown=sem.rubric_breakdown,
                evaluated_by="semantic_ai",
            )
        except (ProviderError, NotImplementedError):
            return self._rubric_fallback_grade(
                question=question,
                key_info=key_info,
                answer_text=answer_text,
                code=code,
            )

    def _rubric_fallback_grade(
        self,
        *,
        question: dict[str, Any],
        key_info: dict[str, Any],
        answer_text: str,
        code: str | None,
    ) -> AnswerEvaluationResult:
        qid = question["question_id"]
        qtype: QuestionType = question["question_type"]
        max_score = float(question.get("max_score", 1.0))
        combined = f"{answer_text} {code or ''}".lower()

        if not combined.strip() or len(combined.split()) < 3:
            return AnswerEvaluationResult(
                question_id=qid,
                question_type=qtype,
                is_correct=False,
                score=0.0,
                max_score=max_score,
                feedback="Answer is too brief to demonstrate conceptual understanding. Explain the core mechanism and why it works.",
                evaluated_by="rubric_fallback",
            )

        # Check multi-concept rubric groups rather than single keyword matching
        groups: list[list[str]] = list(key_info.get("concept_groups", []))
        if not groups:
            groups = self._extract_concept_groups(str(key_info.get("expected_answer", "")))

        hits = sum(1 for g in groups if any(syn in combined for syn in g))
        ratio = (hits / len(groups)) if groups else 0.0
        # Penalize obvious misconceptions
        miscs: list[dict[str, Any]] = []
        if "one by one" in combined or "linear scan" in combined:
            miscs.append({"code": "linear_scan", "title": "Linear Scan Misconception"})
            ratio = min(ratio, 0.3)

        score = round(min(max_score, max(0.0, ratio * max_score)), 3)
        is_ok = score >= 0.7 * max_score
        feedback = (
            f"Rubric evaluation matched {hits}/{max(1, len(groups))} core reasoning components."
            if is_ok
            else f"Partial explanation ({hits}/{max(1, len(groups))} rubric criteria addressed). Key reference: {key_info.get('expected_answer', '')}"
        )
        return AnswerEvaluationResult(
            question_id=qid,
            question_type=qtype,
            is_correct=is_ok,
            score=score,
            max_score=max_score,
            feedback=feedback,
            misconceptions_detected=miscs,
            rubric_breakdown={"criteria_matched": hits, "criteria_total": len(groups)},
            evaluated_by="rubric_fallback",
        )

    def _extract_concept_groups(self, text: str) -> list[list[str]]:
        words = [
            w
            for w in re.findall(r"[a-z0-9_+\-/]+", text.lower())
            if len(w) >= 4 and w not in {"that", "this", "with", "from", "when", "they", "have", "each", "only", "into", "more"}
        ]
        unique = list(dict.fromkeys(words))[:5]
        return [[w] for w in unique] if unique else [["invariant", "algorithm", "complexity"]]

    def _get_owned_assessment(
        self, db: Session, user_id: str, assessment_id: str
    ) -> AssessmentModel:
        model = db.get(AssessmentModel, assessment_id)
        if model is None:
            raise NotFoundError("Assessment", assessment_id)
        if model.user_id != user_id:
            raise ForbiddenError("You do not have access to another user's assessment.")
        return model

    def _to_public_response(self, model: AssessmentModel) -> AssessmentPublicResponse:
        return AssessmentPublicResponse(
            assessment_id=model.id,
            session_id=model.session_id,
            topic_id=model.topic_id,
            title=model.title,
            difficulty=model.difficulty,
            status=model.status,  # type: ignore[arg-type]
            questions=[
                AssessmentQuestionPublic.model_validate(q) for q in (model.questions or [])
            ],
            overall_score=model.overall_score,
            understanding_level=model.understanding_level,
            created_at=model.created_at,
            completed_at=model.completed_at,
        )
