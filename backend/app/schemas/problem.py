"""Practice problem and submission evaluation public schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ProblemExample(BaseModel):
    input: dict[str, Any]
    output: Any
    explanation: str = ""


class ProblemDetail(BaseModel):
    problem_id: str
    topic_id: str
    title: str
    difficulty: Literal["easy", "medium", "hard"]
    description: str
    constraints: list[str] = Field(default_factory=list)
    examples: list[ProblemExample] = Field(default_factory=list)
    hints: list[str] = Field(default_factory=list)
    starter_code: dict[str, str] = Field(default_factory=dict)
    expected_output_format: str
    supported_languages: list[str]
    function_name: str
    public_test_count: int
    hidden_test_count: int
    tags: list[str] = Field(default_factory=list)


SubmissionStatus = Literal[
    "accepted",
    "wrong_answer",
    "runtime_error",
    "compilation_error",
    "time_limit_exceeded",
    "memory_limit_exceeded",
    "evaluation_unavailable",
]


class CreateSubmissionRequest(BaseModel):
    language: Literal["python", "javascript", "cpp", "java"]
    code: str = Field(min_length=1, max_length=16000)
    session_id: str | None = Field(default=None, max_length=64)


class PublicTestCaseResult(BaseModel):
    case_index: int
    is_hidden: bool = False
    passed: bool
    input: dict[str, Any] | None = None
    expected_output: Any | None = None
    actual_output: Any | None = None
    error: str | None = None


class SubmissionResponse(BaseModel):
    submission_id: str
    problem_id: str
    user_id: str
    session_id: str | None = None
    language: str
    status: SubmissionStatus
    passed_count: int
    total_count: int
    hidden_passed_count: int
    hidden_total_count: int
    public_results: list[PublicTestCaseResult] = Field(default_factory=list)
    execution_time_ms: int
    stdout: str = ""
    stderr: str = ""
    error_message: str | None = None
    created_at: datetime


class SubmissionHintResponse(BaseModel):
    submission_id: str
    problem_id: str
    hint: str
    focus_area: str
    is_fallback: bool = False


class SubmissionExplainResponse(BaseModel):
    submission_id: str
    problem_id: str
    explanation: str
    detected_issues: list[str] = Field(default_factory=list)
    complexity_feedback: str = ""
    is_fallback: bool = False
