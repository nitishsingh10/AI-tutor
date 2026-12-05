"""Protected multi-language server-side code execution sandbox."""

from __future__ import annotations

import ast
import json
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

SupportedLanguage = Literal["python", "javascript", "cpp", "java"]

_MAX_CODE_LEN = 8000
_MAX_STDIN_LEN = 2000
_MAX_OUTPUT_LEN = 8000

_FORBIDDEN_AST_NODES = (ast.Global, ast.Nonlocal)
_ALLOWED_PYTHON_MODULES = {
    "math",
    "collections",
    "heapq",
    "bisect",
    "itertools",
    "functools",
    "typing",
}
_FORBIDDEN_PYTHON_CALLS = {
    "open",
    "exec",
    "eval",
    "compile",
    "__import__",
    "getattr",
    "setattr",
    "delattr",
    "globals",
    "locals",
    "vars",
    "dir",
    "breakpoint",
    "memoryview",
}

_JS_RISKY_PATTERNS = [
    (re.compile(r"\brequire\s*\(", re.IGNORECASE), "require() is disabled in the sandbox."),
    (re.compile(r"\bimport\s+", re.IGNORECASE), "ES module imports are disabled in the sandbox."),
    (re.compile(r"\bprocess\b"), "Access to process is disabled in the sandbox."),
    (re.compile(r"\b(child_process|worker_threads|fs|net|http|https|dgram|tls|vm|os)\b"), "Node system/network modules are disabled."),
    (re.compile(r"\b(eval|Function)\s*\("), "Dynamic code evaluation is disabled in the sandbox."),
    (re.compile(r"\bfetch\s*\("), "Network access is disabled in the sandbox."),
]

_ALLOWED_CPP_HEADERS = {
    "iostream",
    "vector",
    "algorithm",
    "string",
    "map",
    "unordered_map",
    "set",
    "unordered_set",
    "queue",
    "stack",
    "deque",
    "cmath",
    "climits",
    "numeric",
    "utility",
    "tuple",
    "array",
    "sstream",
    "iomanip",
}
_CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]', re.MULTILINE)
_CPP_RISKY_PATTERNS = [
    (re.compile(r"\b(system|popen|pclose|execv|execl|execve|fork|vfork|clone|fopen|freopen|remove|rename|getenv|setenv)\s*\("), "System/file calls are disabled in the C++ sandbox."),
    (re.compile(r"\b(__asm__|asm)\b"), "Inline assembly is disabled in the C++ sandbox."),
    (re.compile(r"^\s*#\s*include\s*\"", re.MULTILINE), "Local quoted #include headers are disabled."),
]

_JAVA_RISKY_PATTERNS = [
    (re.compile(r"\bjava\.(io\.File|nio\.file|net|lang\.Runtime|lang\.Process|lang\.reflect|security)\b"), "Restricted Java package referenced."),
    (re.compile(r"\b(ProcessBuilder|Runtime\.getRuntime|System\.getenv|System\.getProperty|ScriptEngine|Class\.forName|URLClassLoader|Thread)\b"), "System/process/network/reflection APIs are disabled in Java sandbox."),
]
_ALLOWED_JAVA_IMPORT_RE = re.compile(r"^\s*import\s+([a-zA-Z0-9_.*]+)\s*;", re.MULTILINE)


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


class SandboxRunResult(BaseModel):
    """Result of executing user code on the server inside the protected sandbox."""

    language: SupportedLanguage
    accepted: bool
    blocked_reason: str | None = None
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    execution_time_ms: int = 0
    timed_out: bool = False


def _apply_child_limits() -> None:
    """Apply OS-level CPU, file size, and open-FD caps to the isolated child."""
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    except (ValueError, OSError):
        pass


def _safe_env() -> dict[str, str]:
    """Minimal environment containing zero secrets or API keys."""
    return {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "LANG": "C.UTF-8",
    }


def _truncate(text: str) -> str:
    if len(text) <= _MAX_OUTPUT_LEN:
        return text
    return text[:_MAX_OUTPUT_LEN] + "\n... [output truncated]"


def _validate_python_ast(code: str, *, require_binary_search: bool = False) -> str | None:
    if len(code) > _MAX_CODE_LEN:
        return f"Submitted code exceeds {_MAX_CODE_LEN} character limit."
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError: {exc}"

    has_bs = False
    for node in ast.walk(tree):
        if isinstance(node, _FORBIDDEN_AST_NODES):
            return "global/nonlocal statements are disabled in the sandbox."
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in _ALLOWED_PYTHON_MODULES:
                    return f"Import '{alias.name}' is not permitted in the sandbox."
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in _ALLOWED_PYTHON_MODULES:
                return f"Import from '{node.module}' is not permitted in the sandbox."
        if isinstance(node, ast.FunctionDef) and node.name == "binary_search":
            has_bs = True
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return "Dunder attribute access is disabled in the sandbox."
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _FORBIDDEN_PYTHON_CALLS
        ):
            return f"Call to '{node.func.id}' is not permitted in the sandbox."
    if require_binary_search and not has_bs:
        return "Define a function named `binary_search(arr, target)`."
    return None


def _validate_js(code: str) -> str | None:
    if len(code) > _MAX_CODE_LEN:
        return f"Submitted code exceeds {_MAX_CODE_LEN} character limit."
    for pattern, reason in _JS_RISKY_PATTERNS:
        if pattern.search(code):
            return reason
    return None


def _validate_cpp(code: str) -> str | None:
    if len(code) > _MAX_CODE_LEN:
        return f"Submitted code exceeds {_MAX_CODE_LEN} character limit."
    for pattern, reason in _CPP_RISKY_PATTERNS:
        if pattern.search(code):
            return reason
    for match in _CPP_INCLUDE_RE.finditer(code):
        header = match.group(2).strip()
        if header not in _ALLOWED_CPP_HEADERS:
            return f"Header <{header}> is not in the C++ sandbox allowlist."
    return None


def _validate_java(code: str) -> str | None:
    if len(code) > _MAX_CODE_LEN:
        return f"Submitted code exceeds {_MAX_CODE_LEN} character limit."
    for pattern, reason in _JAVA_RISKY_PATTERNS:
        if pattern.search(code):
            return reason
    for match in _ALLOWED_JAVA_IMPORT_RE.finditer(code):
        pkg = match.group(1)
        if not pkg.startswith(("java.util.", "java.math.")):
            return f"Java import '{pkg}' is not permitted in the sandbox (only java.util.* and java.math.* allowed)."
    if "class Main" not in code:
        return "Java code must define `public class Main` with `public static void main(String[] args)`."
    return None


def execute_sandbox_code(
    language: SupportedLanguage,
    code: str,
    stdin_data: str = "",
    *,
    timeout_seconds: float = 4.0,
) -> SandboxRunResult:
    """Safely execute learner code in Python, JavaScript, C++, or Java inside an isolated sandbox."""
    if len(stdin_data) > _MAX_STDIN_LEN:
        return SandboxRunResult(
            language=language,
            accepted=False,
            blocked_reason=f"Standard input exceeds {_MAX_STDIN_LEN} character limit.",
        )
    if not code.strip():
        return SandboxRunResult(
            language=language,
            accepted=False,
            blocked_reason="Code editor is empty.",
        )

    if language == "python":
        err = _validate_python_ast(code, require_binary_search=False)
        if err:
            return SandboxRunResult(language=language, accepted=False, blocked_reason=err)
        return _run_python_sandbox(code, stdin_data, timeout_seconds)

    if language == "javascript":
        err = _validate_js(code)
        if err:
            return SandboxRunResult(language=language, accepted=False, blocked_reason=err)
        return _run_js_sandbox(code, stdin_data, timeout_seconds)

    if language == "cpp":
        err = _validate_cpp(code)
        if err:
            return SandboxRunResult(language=language, accepted=False, blocked_reason=err)
        return _run_cpp_sandbox(code, stdin_data, timeout_seconds)

    if language == "java":
        err = _validate_java(code)
        if err:
            return SandboxRunResult(language=language, accepted=False, blocked_reason=err)
        return _run_java_sandbox(code, stdin_data, timeout_seconds)

    return SandboxRunResult(
        language=language,
        accepted=False,
        blocked_reason=f"Unsupported language: {language}",
    )


def _run_subprocess(
    cmd: list[str],
    *,
    cwd: Path,
    stdin_data: str,
    timeout_seconds: float,
    language: SupportedLanguage,
) -> SandboxRunResult:
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=_safe_env(),
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            preexec_fn=_apply_child_limits,
            check=False,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return SandboxRunResult(
            language=language,
            accepted=proc.returncode == 0,
            stdout=_truncate(proc.stdout),
            stderr=_truncate(proc.stderr),
            exit_code=proc.returncode,
            execution_time_ms=elapsed_ms,
            timed_out=False,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return SandboxRunResult(
            language=language,
            accepted=False,
            stderr="Execution timed out (possible infinite loop).",
            exit_code=None,
            execution_time_ms=elapsed_ms,
            timed_out=True,
        )


def _run_python_sandbox(code: str, stdin_data: str, timeout_seconds: float) -> SandboxRunResult:
    wrapper = f"""
import builtins
import io
import math
import collections
import heapq
import bisect
import itertools
import functools
import typing

_ALLOWED_IMPORTS = {{
    "math": math,
    "collections": collections,
    "heapq": heapq,
    "bisect": bisect,
    "itertools": itertools,
    "functools": functools,
    "typing": typing,
}}

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".")[0]
    if root in _ALLOWED_IMPORTS:
        return _ALLOWED_IMPORTS[root]
    raise ImportError(f"Module '{{name}}' is blocked in sandbox")

_stdin_lines = iter({json.dumps(stdin_data.splitlines())})
def _safe_input(prompt=""):
    try:
        return next(_stdin_lines)
    except StopIteration:
        raise EOFError("EOF when reading input")

SAFE_BUILTINS = {{
    "__import__": _safe_import,
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "input": _safe_input,
    "int": int,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "pow": pow,
    "print": print,
    "range": range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "Exception": Exception,
    "ValueError": ValueError,
    "IndexError": IndexError,
    "KeyError": KeyError,
    "EOFError": EOFError,
}}

ns = {{"__builtins__": SAFE_BUILTINS}}
exec(compile({json.dumps(code)}, "<sandbox>", "exec"), ns, ns)
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        script = tmp / "main.py"
        script.write_text(wrapper, encoding="utf-8")
        return _run_subprocess(
            [sys.executable, "-I", str(script)],
            cwd=tmp,
            stdin_data="",
            timeout_seconds=timeout_seconds,
            language="python",
        )


def _run_js_sandbox(code: str, stdin_data: str, timeout_seconds: float) -> SandboxRunResult:
    node_bin = shutil.which("node")
    if not node_bin:
        return SandboxRunResult(
            language="javascript",
            accepted=False,
            blocked_reason="Node.js runtime is not available on this server.",
        )
    with tempfile.TemporaryDirectory() as tmpdir:
        return _run_subprocess(
            [node_bin, "--permission", "-e", code],
            cwd=Path(tmpdir),
            stdin_data=stdin_data,
            timeout_seconds=timeout_seconds,
            language="javascript",
        )


def _run_cpp_sandbox(code: str, stdin_data: str, timeout_seconds: float) -> SandboxRunResult:
    gpp_bin = shutil.which("g++")
    if not gpp_bin:
        return SandboxRunResult(
            language="cpp",
            accepted=False,
            blocked_reason="C++ compiler (g++) is not available on this server.",
        )
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        src = tmp / "main.cpp"
        exe = tmp / "main_bin"
        src.write_text(code, encoding="utf-8")
        compile_res = subprocess.run(
            [gpp_bin, "-std=c++17", "-O2", str(src), "-o", str(exe)],
            cwd=str(tmp),
            env=_safe_env(),
            capture_output=True,
            text=True,
            timeout=6.0,
            check=False,
        )
        if compile_res.returncode != 0:
            return SandboxRunResult(
                language="cpp",
                accepted=False,
                stderr=_truncate(compile_res.stderr or "C++ compilation failed."),
                exit_code=compile_res.returncode,
            )
        return _run_subprocess(
            [str(exe)],
            cwd=tmp,
            stdin_data=stdin_data,
            timeout_seconds=timeout_seconds,
            language="cpp",
        )


def _run_java_sandbox(code: str, stdin_data: str, timeout_seconds: float) -> SandboxRunResult:
    javac_bin = shutil.which("javac")
    java_bin = shutil.which("java")
    if not javac_bin or not java_bin:
        return SandboxRunResult(
            language="java",
            accepted=False,
            blocked_reason="Java compiler/runtime is not available on this server.",
        )
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        src = tmp / "Main.java"
        src.write_text(code, encoding="utf-8")
        compile_res = subprocess.run(
            [javac_bin, str(src)],
            cwd=str(tmp),
            env=_safe_env(),
            capture_output=True,
            text=True,
            timeout=8.0,
            check=False,
        )
        if compile_res.returncode != 0:
            return SandboxRunResult(
                language="java",
                accepted=False,
                stderr=_truncate(compile_res.stderr or "Java compilation failed."),
                exit_code=compile_res.returncode,
            )
        return _run_subprocess(
            [java_bin, "-Xmx128m", "-cp", str(tmp), "Main"],
            cwd=tmp,
            stdin_data=stdin_data,
            timeout_seconds=timeout_seconds,
            language="java",
        )


def run_binary_search_sandbox(
    code: str,
    test_cases: list[dict[str, Any]],
    *,
    timeout_seconds: float = 2.0,
) -> SandboxEvaluationResult:
    """Backward-compatible isolated evaluator for `binary_search(arr, target)` unit tests."""
    err = _validate_python_ast(code, require_binary_search=True)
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

try:
    resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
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
                env=_safe_env(),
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
