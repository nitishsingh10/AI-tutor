"""Deterministic Mock AI Provider for key-free local frontend development and tests."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel

from app.providers.base import AIProvider

T = TypeVar("T", bound=BaseModel)


class MockTutorProvider(AIProvider):
    """Key-free Socratic mock provider for local development without external AI keys."""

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
        # Build schema-valid deterministic payload based on target model name
        name = response_model.__name__
        if name == "SocraticTutorReplyPayload":
            return response_model.model_validate(
                {
                    "reply": self._craft_reply(system_prompt, user_prompt),
                    "pedagogical_intent": self._infer_intent(system_prompt, user_prompt),
                    "identified_concepts": self._extract_concepts(system_prompt, user_prompt),
                    "misconceptions": [],
                    "next_question": "What step or invariant should happen next?",
                }
            )
        if name == "SemanticEvaluationPayload":
            return response_model.model_validate(
                {
                    "score": 0.75,
                    "is_correct": True,
                    "feedback": "Good conceptual reasoning. Verify boundary conditions and asymptotic complexity to make your answer complete.",
                    "misconceptions": [],
                    "rubric_breakdown": {"concept": 0.8, "completeness": 0.7},
                }
            )
        raise NotImplementedError(f"MockTutorProvider does not support structured model {name}")

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> AsyncIterator[str]:
        reply = self._craft_reply(system_prompt, user_prompt)
        words = reply.split(" ")
        for idx, word in enumerate(words):
            yield word + (" " if idx < len(words) - 1 else "")
            await asyncio.sleep(0)

    def _infer_intent(self, system_prompt: str, user_prompt: str) -> str:
        lower = user_prompt.lower()
        if "hint" in lower or "stuck" in lower:
            return "hint"
        if "debug" in system_prompt.lower() or "code" in lower:
            return "correct"
        if "compare" in lower or "vs" in lower:
            return "compare"
        if "teaching" in system_prompt.lower():
            return "explain"
        return "question"

    def _extract_concepts(self, system_prompt: str, _user_prompt: str) -> list[str]:
        concepts: list[str] = []
        for kw, label in (
            ("binary search", "halving search interval"),
            ("sorted", "sorted invariant"),
            ("two pointers", "converging pointers"),
            ("sliding window", "incremental window update"),
            ("dynamic programming", "overlapping subproblems"),
            ("bfs", "FIFO level traversal"),
            ("dfs", "depth-first backtracking"),
        ):
            if kw in system_prompt.lower():
                concepts.append(label)
        return concepts[:3] or ["algorithm invariant", "complexity analysis"]

    def _craft_reply(self, system_prompt: str, user_prompt: str) -> str:
        lower = user_prompt.lower()
        if "binary search" in system_prompt.lower():
            if "unsorted" in lower or "one by one" in lower or "linear" in lower:
                return (
                    "Careful! Checking elements one by one is Linear Search O(n), and Binary Search requires a sorted invariant "
                    "so comparing `arr[mid]` lets us discard half the search interval in one step.\n\n"
                    "Try computing `mid = floor((low + high) / 2)` first: which index do we inspect first?"
                )
            if "debug" in system_prompt.lower() or "infinite" in lower or "low = mid" in lower:
                return (
                    "Let's trace what happens when `low` and `high` are adjacent (for example `low = 5, high = 6`). "
                    "Since `mid = floor((5 + 6) / 2) = 5`, setting `low = mid` leaves `low` unchanged—causing an infinite loop! "
                    "How should `low` update when `arr[mid] < target`?"
                )
            return (
                "Great focus on Binary Search! Remember the core loop invariant: `low` and `high` bracket every remaining candidate.\n\n"
                "At each step, we compute `mid = low + (high - low) // 2` and compare `arr[mid]` with `target`. "
                "Walk me through your next comparison and how `low` or `high` updates afterward."
            )
        return (
            "Let's break this problem down step by step rather than jumping straight to the final code.\n\n"
            "1. Identify the core invariant or data structure that avoids redundant work.\n"
            "2. Trace the initial state and one concrete transition on a small 4-5 item example.\n\n"
            "What state variables will you initialize first, and how do they update on the first iteration?"
        )
