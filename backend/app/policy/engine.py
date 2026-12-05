"""Deterministic Tutoring Policy Engine state machine."""

from __future__ import annotations

from app.contracts.assessment import AssessmentClassification
from app.contracts.session import RunStatus, SessionState
from app.contracts.tutor import PolicyDecision, TutorAction, UnderstandingLevel


class RunAlreadyCompletedError(Exception):
    """Raised when a learner attempts a 4th turn or submits after run completion."""


class TutoringPolicyEngine:
    """Authoritative state machine enforcing all competition tutoring limits."""

    MAX_TURNS = 3
    MAX_HINTS = 2

    def decide(
        self,
        session: SessionState,
        classification: AssessmentClassification,
    ) -> PolicyDecision:
        """Compute the next permitted tutoring action solely from deterministic state."""
        if session.run_status == RunStatus.COMPLETED or session.turns_used >= self.MAX_TURNS:
            raise RunAlreadyCompletedError(
                "This learning run is already complete. Start a new run to try again."
            )

        next_turn = session.turns_used + 1
        hints_used = session.hints_used
        clarification_used = session.clarification_used

        # 1. Explicit Show Solution immediately reveals solution and ends run
        if classification == AssessmentClassification.SHOW_SOLUTION:
            return PolicyDecision(
                action=TutorAction.REVEAL_SOLUTION,
                hint_number=None,
                next_turn_number=next_turn,
                next_hints_used=hints_used,
                next_clarification_used=clarification_used,
                run_completed=True,
                solution_revealed=True,
                understanding_level=UnderstandingLevel.GETTING_STARTED,
                allow_full_visualization=True,
                allow_guided_visualization=False,
                reason_code="explicit_show_solution",
            )

        # 2. Correct answer (regardless of turn number) completes run immediately
        if classification == AssessmentClassification.CORRECT:
            level = (
                UnderstandingLevel.DEMONSTRATED_UNDERSTANDING
                if hints_used == 0
                else UnderstandingLevel.DEVELOPING
            )
            return PolicyDecision(
                action=TutorAction.COMPLETE_SUMMARY,
                hint_number=None,
                next_turn_number=next_turn,
                next_hints_used=hints_used,
                next_clarification_used=clarification_used,
                run_completed=True,
                solution_revealed=False,
                understanding_level=level,
                allow_full_visualization=True,
                allow_guided_visualization=False,
                reason_code="correct_answer",
            )

        # 3. Turn 3 final opportunity: any non-correct answer triggers solution reveal + summary
        if next_turn >= self.MAX_TURNS:
            return PolicyDecision(
                action=TutorAction.REVEAL_SOLUTION,
                hint_number=None,
                next_turn_number=next_turn,
                next_hints_used=hints_used,
                next_clarification_used=clarification_used,
                run_completed=True,
                solution_revealed=True,
                understanding_level=UnderstandingLevel.GETTING_STARTED,
                allow_full_visualization=True,
                allow_guided_visualization=False,
                reason_code=f"turn_3_not_correct_{classification.value}",
            )

        # 4. Empty, off-topic, or prompt-injection on Turns 1-2: brief redirect, no hint consumed
        if classification in {
            AssessmentClassification.EMPTY,
            AssessmentClassification.OFF_TOPIC,
            AssessmentClassification.PROMPT_INJECTION,
        }:
            return PolicyDecision(
                action=TutorAction.REDIRECT,
                hint_number=None,
                next_turn_number=next_turn,
                next_hints_used=hints_used,
                next_clarification_used=clarification_used,
                run_completed=False,
                solution_revealed=False,
                understanding_level=None,
                allow_full_visualization=False,
                allow_guided_visualization=False,
                reason_code=f"redirect_{classification.value}",
            )

        # 5. Neutral clarification permitted ONLY on Turn 1 when unused and no hints given
        if (
            classification == AssessmentClassification.CLARIFICATION_NEEDED
            and next_turn == 1
            and not clarification_used
            and hints_used == 0
        ):
            return PolicyDecision(
                action=TutorAction.ASK_CLARIFICATION,
                hint_number=None,
                next_turn_number=next_turn,
                next_hints_used=hints_used,
                next_clarification_used=True,
                run_completed=False,
                solution_revealed=False,
                understanding_level=None,
                allow_full_visualization=False,
                allow_guided_visualization=False,
                reason_code="turn_1_neutral_clarification",
            )

        # 6. Incorrect or partially correct (or clarification disallowed): progressive hint
        # Note: If clarification was used in Turn 1, Turn 2 gets Hint 1 (only Hint 1 during run).
        if hints_used < self.MAX_HINTS:
            next_hint_number = hints_used + 1
            return PolicyDecision(
                action=TutorAction.GIVE_HINT,
                hint_number=next_hint_number,
                next_turn_number=next_turn,
                next_hints_used=next_hint_number,
                next_clarification_used=clarification_used,
                run_completed=False,
                solution_revealed=False,
                understanding_level=None,
                allow_full_visualization=False,
                allow_guided_visualization=True,
                reason_code=f"progressive_hint_{next_hint_number}",
            )

        # Defensive safeguard (unreachable in 3-turn flow unless hint budget already maxed)
        return PolicyDecision(
            action=TutorAction.REVEAL_SOLUTION,
            hint_number=None,
            next_turn_number=next_turn,
            next_hints_used=hints_used,
            next_clarification_used=clarification_used,
            run_completed=True,
            solution_revealed=True,
            understanding_level=UnderstandingLevel.GETTING_STARTED,
            allow_full_visualization=True,
            allow_guided_visualization=False,
            reason_code="hint_budget_exhausted_reveal",
        )
