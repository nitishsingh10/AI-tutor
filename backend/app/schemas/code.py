"""Code execution request and response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CodeRunRequest(BaseModel):
    language: Literal["python", "javascript", "cpp", "java"] = "python"
    code: str = Field(min_length=1, max_length=16000)
    stdin: str = Field(default="", max_length=4000)


class CodeSubmitRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=96)
    language: Literal["python", "javascript", "cpp", "java"]
    code: str = Field(min_length=1, max_length=16000)
    session_id: str | None = Field(default=None, max_length=64)


class CodeExecutionResponse(BaseModel):
    language: str
    status: Literal[
        "completed",
        "runtime_error",
        "compilation_error",
        "time_limit_exceeded",
        "memory_limit_exceeded",
        "blocked",
        "execution_unavailable",
    ]
    accepted: bool
    isolation_level: Literal["docker", "local_restricted", "disabled"]
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    execution_time_ms: int = 0
    timed_out: bool = False
    blocked_reason: str | None = None


class LanguageRuntimeInfo(BaseModel):
    language: Literal["python", "javascript", "cpp", "java"]
    display_name: str
    runtime_available: bool
    execution_enabled: bool
    isolation_level: Literal["docker", "local_restricted", "disabled"]
    version_hint: str = ""


class LanguagesResponse(BaseModel):
    execution_mode: Literal["disabled", "docker", "local_restricted"]
    execution_available: bool
    languages: list[LanguageRuntimeInfo]
