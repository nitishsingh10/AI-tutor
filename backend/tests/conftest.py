"""Shared deterministic MockAIProvider and test helpers."""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from pydantic import BaseModel

from app.engines.assessment import LLMAssessmentPayload, LLMCritiquePayload
from app.engines.tutor import LLMTutorPayload
from app.providers.base import AIProvider

T = TypeVar("T", bound=BaseModel)


class ScriptedMockProvider(AIProvider):
    """Deterministic AIProvider mock for testing assessment, critique, and tutoring."""

    def __init__(
        self,
        *,
        assess_fn: Callable[[str, str], LLMAssessmentPayload] | None = None,
        critique_fn: Callable[[str, str], LLMCritiquePayload] | None = None,
        tutor_fn: Callable[[str, str], LLMTutorPayload] | None = None,
        error_to_raise: Exception | None = None,
    ) -> None:
        self._assess_fn = assess_fn
        self._critique_fn = critique_fn
        self._tutor_fn = tutor_fn
        self._error_to_raise = error_to_raise
        self.calls: list[str] = []

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return "mock-tutor-v1"

    def is_configured(self) -> bool:
        return True

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        temperature: float = 0.2,
    ) -> T:
        self.calls.append(response_model.__name__)
        if self._error_to_raise is not None:
            raise self._error_to_raise

        if response_model is LLMAssessmentPayload and self._assess_fn:
            return self._assess_fn(system_prompt, user_prompt)  # type: ignore[return-value]
        if response_model is LLMCritiquePayload and self._critique_fn:
            return self._critique_fn(system_prompt, user_prompt)  # type: ignore[return-value]
        if response_model is LLMTutorPayload and self._tutor_fn:
            return self._tutor_fn(system_prompt, user_prompt)  # type: ignore[return-value]

        raise AssertionError(f"Unhandled schema {response_model.__name__} in ScriptedMockProvider")


def default_tutor_fn(system_prompt: str, user_prompt: str) -> LLMTutorPayload:
    """Context-aware mock tutor respecting action instructions in system_prompt."""
    if "Ask ONE genuinely neutral clarifying question" in system_prompt:
        return LLMTutorPayload(
            message="Could you clarify which part of the Binary Search trace you are unsure about first?",
            contains_clue=False,
        )
    if "Give a brief, polite redirect" in system_prompt:
        return LLMTutorPayload(
            message="That seems unrelated to our Binary Search problem. Please share how Binary Search finds 31.",
            contains_clue=False,
        )
    if "Provide Hint 1 of 2" in system_prompt or "Lesson Step 1 of 2" in system_prompt:
        return LLMTutorPayload(
            message=(
                "Let's start from the beginning: set low = 0 and high = 8, calculate the first middle "
                "index using mid = floor((low + high) / 2), and compare that element with 31."
            ),
            contains_clue=True,
            target_gap="first middle index calculation",
        )
    if "Provide Hint 2 of 2" in system_prompt or "Lesson Step 2 of 2" in system_prompt:
        return LLMTutorPayload(
            message=(
                "Since array[4] = 23 is smaller than 31, update low = mid + 1 to narrow the search "
                "to the right half, then trace the remaining middle checks and count how many middle "
                "elements are inspected."
            ),
            contains_clue=True,
            target_gap="boundary updates and remaining iterations",
        )
    if "Confirm the learner's correct understanding" in system_prompt:
        return LLMTutorPayload(
            message="Great work! You accurately traced every bound, middle check, and final position.",
            contains_clue=False,
            label_explanation="You correctly traced all iterations, boundary updates, index 5, and 3 elements inspected.",
            demonstrated_strengths=["Accurate low/high bounds", "Exact mid sequence 4, 6, 5", "Correct final index 5"],
            missing_understanding=[],
            next_step_recommendation=(
                "Try tracing Binary Search when the target is absent (e.g., searching for 6 in [1, 4, 7, 10, 13]) "
                "to observe how low > high ends the search."
            ),
        )
    return LLMTutorPayload(
        message="Here is the worked Binary Search solution and a summary of your progress.",
        contains_clue=False,
        label_explanation="The worked solution was needed to complete this problem.",
        demonstrated_strengths=[],
        missing_understanding=["Complete step-by-step boundary updates and trace"],
        next_step_recommendation="Practise updating low = mid + 1 and high = mid - 1 across each iteration.",
    )
