"""Optional Stretch Feature: Strictly isolated subprocess code evaluator for Binary Search."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from pydantic import BaseModel

_FORBIDDEN_AST_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)
_FORBIDDEN_CALLS = {
    "open",
    "exec",
    "eval",
    "compile",
    "__import__",
    "input",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "dir",
    "breakpoint",
}


class SandboxTestCaseResult(BaseModel):
    array: list[int]
    target: int
    expected: int
    actual: int | None = None
    passed: bool
    error: str | None = None


class SandboxEvaluationResult(BaseModel):
    accepted: bool
    passed_count: int
    total_count: int
    results: list[SandboxTestCaseResult]
    error: str | None = None


def _validate_ast(code: str) -> str | None:
    if len(code) > 4000:
        return "Submitted code exceeds 4000 character limit."
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError: {exc}"

    has_binary_search = False
    for node in ast.walk(tree):
        if isinstance(node, _FORBIDDEN_AST_NODES):
            return "Imports and global/nonlocal statements are disabled in the sandbox."
        if isinstance(node, ast.FunctionDef) and node.name == "binary_search":
            has_binary_search = True
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return "Dunder attribute access is disabled in the sandbox."
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _FORBIDDEN_CALLS
        ):
            return f"Call to '{node.func.id}' is not permitted in the sandbox."
    if not has_binary_search:
        return "Define a function named `binary_search(arr, target)`."
    return None


def run_binary_search_sandbox(
    code: str,
    test_cases: list[dict[str, Any]],
    *,
    timeout_seconds: float = 2.0,
) -> SandboxEvaluationResult:
    """Execute learner-submitted `binary_search(arr, target)` in an isolated subprocess."""
    err = _validate_ast(code)
    if err:
        return SandboxEvaluationResult(
            accepted=False,
            passed_count=0,
            total_count=len(test_cases),
            results=[],
            error=err,
        )

    runner_script = f"""
import json
import resource

# Strict memory and CPU limits
try:
    resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
    resource.setrlimit(resource.RLIMIT_AS, (64 * 1024 * 1024, 64 * 1024 * 1024))
except Exception:
    pass

SAFE_BUILTINS = {{
    "len": len,
    "range": range,
    "min": min,
    "max": max,
    "abs": abs,
    "int": int,
    "bool": bool,
    "list": list,
    "enumerate": enumerate,
    "ValueError": ValueError,
    "IndexError": IndexError,
}}

namespace = {{"__builtins__": SAFE_BUILTINS}}
user_code = {json.dumps(code)}
cases = {json.dumps(test_cases)}

exec(compile(user_code, "<learner>", "exec"), namespace, namespace)
fn = namespace["binary_search"]
out = []
for case in cases:
    try:
        actual = fn(list(case["array"]), case["target"])
        passed = actual == case["expected"]
        out.append({{
            "array": case["array"],
            "target": case["target"],
            "expected": case["expected"],
            "actual": actual if isinstance(actual, int) else None,
            "passed": bool(passed),
            "error": None if isinstance(actual, int) else "Return value must be an int",
        }})
    except Exception as exc:
        out.append({{
            "array": case["array"],
            "target": case["target"],
            "expected": case["expected"],
            "actual": None,
            "passed": False,
            "error": str(exc),
        }})
print(json.dumps(out))
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = Path(tmpdir) / "runner.py"
        script_path.write_text(runner_script, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", str(script_path)],
                cwd=tmpdir,
                env={"PATH": ""},
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return SandboxEvaluationResult(
                accepted=False,
                passed_count=0,
                total_count=len(test_cases),
                results=[],
                error="Execution timed out (check for infinite loops).",
            )

        if proc.returncode != 0:
            return SandboxEvaluationResult(
                accepted=False,
                passed_count=0,
                total_count=len(test_cases),
                results=[],
                error=proc.stderr.strip()[:300] or "Sandbox execution error.",
            )

        try:
            raw_results = json.loads(proc.stdout.strip())
            parsed = [SandboxTestCaseResult.model_validate(item) for item in raw_results]
        except (ValueError, TypeError, KeyError) as exc:
            return SandboxEvaluationResult(
                accepted=False,
                passed_count=0,
                total_count=len(test_cases),
                results=[],
                error=f"Invalid sandbox output: {exc}",
            )

        passed_count = sum(1 for r in parsed if r.passed)
        return SandboxEvaluationResult(
            accepted=passed_count == len(parsed),
            passed_count=passed_count,
            total_count=len(parsed),
            results=parsed,
        )
