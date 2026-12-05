"""Module and Concept Card contracts for reusable multi-concept architecture."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class ConceptSection(BaseModel):
    """A section of source-grounded learning material with provenance metadata."""

    section_id: str
    title: str
    source_page: str
    content: str
    tags: list[str] = Field(default_factory=list)


class EvaluationCheckpoint(BaseModel):
    """A required conceptual or procedural checkpoint in the rubric."""

    checkpoint_id: str
    title: str
    description: str
    required_for_trace: bool = False
    conceptual: bool = True


class MisconceptionRule(BaseModel):
    """A known domain misconception pattern and targeted remediation focus."""

    code: str
    title: str
    description: str
    remediation_focus: str
    recommendation_text: str


class HintTemplate(BaseModel):
    """Progressive hint guidance without hardcoding a single canned reply."""

    level: int = Field(ge=1, le=2)
    pedagogical_goal: str
    guidance: str
    forbidden_reveals: list[str] = Field(default_factory=list)


class PracticeProblem(BaseModel):
    """The concrete problem presented to the learner."""

    prompt: str
    requirements: list[str]
    input_data: dict[str, Any]
    expected_final_result: dict[str, Any]
    reference_steps: list[dict[str, Any]]
    reference_explanation: str


class ExtensionActivity(BaseModel):
    """Approved extension activity from the Concept Card."""

    extension_id: str
    title: str
    description: str
    recommendation_text: str


class ConceptCard(BaseModel):
    """Structured source-of-truth Concept Card for a learning module."""

    module_id: str
    title: str
    category: str = "Algorithms"
    difficulty: str = "Beginner"
    viz_type: str = "binary_search"
    complexity: str = ""
    preview_snippet: str = ""
    learning_objective: str
    sections: list[ConceptSection]
    core_rules: list[str]
    important_points: list[str]
    practice_problem: PracticeProblem
    evaluation_checkpoints: list[EvaluationCheckpoint]
    misconception_rules: list[MisconceptionRule]
    hint_templates: list[HintTemplate]
    course_steps: list[str] = Field(default_factory=list)
    extensions: list[ExtensionActivity]
    sample_answers: list[dict[str, str]] = Field(default_factory=list)
    optional_coding_test_cases: list[dict[str, Any]] = Field(default_factory=list)
    starter_code: dict[str, str] = Field(default_factory=dict)


class LearningModule(ABC):
    """Abstract interface that any future programming concept module must implement."""

    @property
    @abstractmethod
    def module_id(self) -> str:
        """Unique stable identifier for the module."""

    @abstractmethod
    def get_concept_card(self) -> ConceptCard:
        """Return the validated Concept Card source of truth."""

    @abstractmethod
    def verify_claims(self, claimed_facts: dict[str, Any]) -> dict[str, Any]:
        """Run deterministic domain verification on objective claims."""

    @abstractmethod
    def build_reference_trace(self) -> list[dict[str, Any]]:
        """Generate the authoritative step-by-step execution trace."""

    @abstractmethod
    def get_public_problem_payload(self) -> dict[str, Any]:
        """Return only non-spoiler problem data safe to display from Turn 0."""

    def get_starter_code(self) -> dict[str, str]:
        """Return language-keyed starter code templates for the sandbox."""
        return dict(self.get_concept_card().starter_code)

    def get_spoiler_patterns(self) -> list[str]:
        """Optional regex strings representing full-solution spoilers to guard in hints/clarifications."""
        return []
