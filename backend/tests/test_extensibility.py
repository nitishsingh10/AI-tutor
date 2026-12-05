"""Level B extensibility tests proving future modules plug in without core rewrites."""

from typing import Any

from app.contracts.module import (
    ConceptCard,
    ConceptSection,
    EvaluationCheckpoint,
    ExtensionActivity,
    HintTemplate,
    LearningModule,
    MisconceptionRule,
    PracticeProblem,
)
from app.modules.registry import ModuleRegistry, create_default_registry


class DummyTwoPointerModule(LearningModule):
    @property
    def module_id(self) -> str:
        return "two_pointers"

    def get_concept_card(self) -> ConceptCard:
        return ConceptCard(
            module_id="two_pointers",
            title="Two Pointers",
            learning_objective="Explain two-pointer sum search on a sorted array.",
            sections=[ConceptSection(section_id="intro", title="Intro", source_page="1", content="Move left/right pointers.")],
            core_rules=["Start left=0, right=n-1."],
            important_points=["Input must be sorted."],
            practice_problem=PracticeProblem(
                prompt="Find pair summing to 10.",
                requirements=["Trace left and right."],
                input_data={"array": [1, 3, 7, 9], "target": 10},
                expected_final_result={"pair": [0, 3]},
                reference_steps=[{"left": 0, "right": 3}],
                reference_explanation="1 + 9 = 10.",
            ),
            evaluation_checkpoints=[EvaluationCheckpoint(checkpoint_id="bounds", title="Bounds", description="Track left/right")],
            misconception_rules=[
                MisconceptionRule(
                    code="nested_loop",
                    title="Nested Loop",
                    description="Uses O(n^2) scan",
                    remediation_focus="moving inward from both ends",
                    recommendation_text="Practise inward pointer movement.",
                )
            ],
            hint_templates=[
                HintTemplate(level=1, pedagogical_goal="Start pointers", guidance="Start left=0, right=3."),
                HintTemplate(level=2, pedagogical_goal="Compare sum", guidance="Compare sum with target."),
            ],
            extensions=[ExtensionActivity(extension_id="ext", title="3Sum", description="Extend", recommendation_text="Try 3Sum.")],
        )

    def verify_claims(self, claimed_facts: dict[str, Any]) -> dict[str, Any]:
        return {"verified": True, "extracted_claims": claimed_facts, "mismatches": [], "confirmed_points": [], "missing_trace_elements": []}

    def build_reference_trace(self) -> list[dict[str, Any]]:
        return [{"left": 0, "right": 3}]

    def get_public_problem_payload(self) -> dict[str, Any]:
        return {"module_id": self.module_id, "title": "Two Pointers"}


def test_default_competition_registry_locks_binary_search_only():
    reg = create_default_registry()
    assert reg.list_registered_ids() == ["binary_search"]
    assert reg.get_active().module_id == "binary_search"


def test_registry_accepts_future_learning_module_without_engine_changes():
    reg = ModuleRegistry(active_module_id="two_pointers")
    reg.register(DummyTwoPointerModule())
    assert reg.get_active().module_id == "two_pointers"
    assert reg.get_active().get_concept_card().title == "Two Pointers"
