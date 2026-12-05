"""Reusable contracts for the Level B learning engine and Level A Binary Search flow."""

from app.contracts.assessment import (
    AssessmentClassification,
    AssessmentResult,
    CheckpointEvidence,
    CritiqueReview,
    DeterministicVerification,
    MisconceptionFinding,
)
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
from app.contracts.session import (
    CreateSessionRequest,
    InteractionRequest,
    InteractionResponse,
    RunStatus,
    SessionState,
    TurnRecord,
)
from app.contracts.tutor import (
    LearningSummary,
    PolicyDecision,
    TutorAction,
    TutorResponse,
    UnderstandingLevel,
)
from app.contracts.visualization import (
    ArrayElementState,
    BinarySearchVizState,
    VisualizationMode,
    VisualizationSpec,
    VisualizationStep,
)

__all__ = [
    "ArrayElementState",
    "AssessmentClassification",
    "AssessmentResult",
    "BinarySearchVizState",
    "CheckpointEvidence",
    "ConceptCard",
    "ConceptSection",
    "CreateSessionRequest",
    "CritiqueReview",
    "DeterministicVerification",
    "EvaluationCheckpoint",
    "ExtensionActivity",
    "HintTemplate",
    "InteractionRequest",
    "InteractionResponse",
    "LearningModule",
    "LearningSummary",
    "MisconceptionFinding",
    "MisconceptionRule",
    "PolicyDecision",
    "PracticeProblem",
    "RunStatus",
    "SessionState",
    "TurnRecord",
    "TutorAction",
    "TutorResponse",
    "UnderstandingLevel",
    "VisualizationMode",
    "VisualizationSpec",
    "VisualizationStep",
]
