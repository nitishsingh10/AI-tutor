"""Secure multi-language code execution and practice problem test-harness service."""

from __future__ import annotations

import ast
import json
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Literal

from app.core.errors import ServiceUnavailableAppError
from app.engines.sandbox import (
    _validate_cpp,
    _validate_java,
    _validate_js,
    _validate_python_ast,
)
from app.schemas.code import CodeExecutionResponse, LanguageRuntimeInfo, LanguagesResponse

ExecutionMode = Literal["disabled", "docker", "local_restricted"]
SupportedLang = Literal["python", "javascript", "cpp", "java"]

_MAX_OUTPUT_LEN = 8000

# Additional hardening checks for local_restricted mode beyond legacy sandbox checks
_JAVA_UNICODE_ESCAPE_RE = re.compile(r"\\u[0-9a-fA-F]{4}")
_CPP_OBFUSCATION_RE = re.compile(r"(##|\b__attribute__\b|\bpragma\b)")
_JS_BYPASS_RE = re.compile(r"\b(globalThis|global|import\s*\(|Proxy|Reflect)\b")


def _safe_env() -> dict[str, str]:
    return {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}


_DOCKER_SANDBOX_RUNNER = """
import json, pathlib, subprocess, sys
payload = json.loads(sys.stdin.read())
work = pathlib.Path("/tmp/work")
work.mkdir(parents=True, exist_ok=True)
lang = payload["language"]
code = payload["code"]
stdin_data = payload["stdin"]
timeout_s = float(payload["timeout"])
safe_env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": "/tmp/work"}
if lang == "python":
    src = work / "main.py"
    src.write_text(code, encoding="utf-8")
    run_cmd = ["python3", "-I", str(src)]
elif lang == "javascript":
    src = work / "main.js"
    src.write_text(code, encoding="utf-8")
    run_cmd = ["node", "--max-old-space-size=64", str(src)]
elif lang == "cpp":
    src = work / "main.cpp"
    exe = work / "a.out"
    src.write_text(code, encoding="utf-8")
    comp = subprocess.run(["g++", "-std=c++17", "-O2", str(src), "-o", str(exe)], cwd=str(work), env=safe_env, capture_output=True, text=True, timeout=10.0)
    if comp.returncode != 0:
        print(json.dumps({"phase": "compile", "rc": comp.returncode, "stdout": comp.stdout, "stderr": comp.stderr, "timed_out": False}))
        sys.exit(0)
    run_cmd = [str(exe)]
else:
    src = work / "Main.java"
    src.write_text(code, encoding="utf-8")
    comp = subprocess.run(["javac", "-d", str(work), str(src)], cwd=str(work), env=safe_env, capture_output=True, text=True, timeout=10.0)
    if comp.returncode != 0:
        print(json.dumps({"phase": "compile", "rc": comp.returncode, "stdout": comp.stdout, "stderr": comp.stderr, "timed_out": False}))
        sys.exit(0)
    run_cmd = ["java", "-Xmx128m", "-cp", str(work), "Main"]
try:
    proc = subprocess.run(run_cmd, cwd=str(work), env=safe_env, input=stdin_data, capture_output=True, text=True, timeout=timeout_s)
    print(json.dumps({"phase": "run", "rc": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "timed_out": False}))
except subprocess.TimeoutExpired:
    print(json.dumps({"phase": "run", "rc": 124, "stdout": "", "stderr": "Execution timed out.", "timed_out": True}))
""".strip()


def _docker_cli_env() -> dict[str, str]:
    env = _safe_env()
    for key in ("DOCKER_HOST", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH"):
        val = os.environ.get(key)
        if val:
            env[key] = val
    return env


def _apply_strict_limits() -> None:
    """Apply CPU, memory, file-size, open-FD, and process caps to child processes."""
    for limit, vals in (
        (resource.RLIMIT_CPU, (2, 2)),
        (resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024)),
        (resource.RLIMIT_NOFILE, (64, 64)),
        (resource.RLIMIT_DATA, (256 * 1024 * 1024, 256 * 1024 * 1024)),
    ):
        try:
            resource.setrlimit(limit, vals)
        except (ValueError, OSError):
            pass


def _truncate(text: str) -> str:
    return text if len(text) <= _MAX_OUTPUT_LEN else text[:_MAX_OUTPUT_LEN] + "\n... [output truncated]"


class CodeExecutionService:
    """Executes code and practice test suites under strict isolation boundaries."""

    def __init__(
        self,
        *,
        mode: ExecutionMode = "disabled",
        docker_image: str = "ai-tutor-sandbox:latest",
        timeout_seconds: float = 4.0,
    ) -> None:
        self._mode = mode
        self._docker_image = docker_image
        self._timeout = timeout_seconds

    @property
    def mode(self) -> ExecutionMode:
        return self._mode

    def is_available(self) -> bool:
        if self._mode == "disabled":
            return False
        if self._mode == "docker":
            return shutil.which("docker") is not None
        return True

    def list_languages(self) -> LanguagesResponse:
        available_map = {
            "python": True,
            "javascript": shutil.which("node") is not None,
            "cpp": shutil.which("g++") is not None,
            "java": bool(shutil.which("javac") and shutil.which("java")),
        }
        if self._mode == "docker":
            docker_ok = shutil.which("docker") is not None
            available_map = {k: docker_ok for k in available_map}
        elif self._mode == "disabled":
            available_map = {k: False for k in available_map}

        display = {
            "python": ("Python 3", "Python 3.13"),
            "javascript": ("JavaScript (Node.js)", "Node.js"),
            "cpp": ("C++17", "g++ C++17"),
            "java": ("Java", "JDK 17+"),
        }
        langs = [
            LanguageRuntimeInfo(
                language=lang,  # type: ignore[arg-type]
                display_name=display[lang][0],
                runtime_available=avail,
                execution_enabled=(self._mode != "disabled" and avail),
                isolation_level=self._mode,
                version_hint=display[lang][1],
            )
            for lang, avail in available_map.items()
        ]
        return LanguagesResponse(
            execution_mode=self._mode,
            execution_available=self.is_available(),
            languages=langs,
        )

    def run_code(
        self,
        *,
        language: SupportedLang,
        code: str,
        stdin_data: str = "",
        require_available: bool = True,
    ) -> CodeExecutionResponse:
        if self._mode == "disabled":
            if require_available:
                raise ServiceUnavailableAppError(
                    "Arbitrary code execution is disabled because container-level sandbox isolation is not active. "
                    "Set CODE_EXECUTION_MODE=docker (or local_restricted for trusted local development).",
                    code="EXECUTION_UNAVAILABLE",
                )
            return CodeExecutionResponse(
                language=language,
                status="execution_unavailable",
                accepted=False,
                isolation_level="disabled",
                blocked_reason="Code execution sandbox is disabled.",
            )

        err = self._validate_static(language, code)
        if err:
            return CodeExecutionResponse(
                language=language,
                status="blocked",
                accepted=False,
                isolation_level=self._mode,
                blocked_reason=err,
                stderr=err,
            )

        if self._mode == "docker":
            return self._run_in_docker(language, code, stdin_data)
        return self._run_local_restricted(language, code, stdin_data)

    def evaluate_problem_submission(
        self,
        *,
        language: SupportedLang,
        code: str,
        function_name: str,
        param_names: list[str],
        param_types: dict[str, str],
        return_type: str,
        test_cases: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Execute learner solution against all public + hidden test cases safely."""
        if self._mode == "disabled":
            return {
                "status": "evaluation_unavailable",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": sum(1 for t in test_cases if t.get("is_hidden")),
                "public_results": [],
                "execution_time_ms": 0,
                "stdout": "",
                "stderr": "",
                "error_message": "Code execution is disabled because container-level isolation is not enabled.",
            }

        err = self._validate_static(language, code)
        if err:
            return {
                "status": "compilation_error" if language in {"cpp", "java"} else "runtime_error",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": sum(1 for t in test_cases if t.get("is_hidden")),
                "public_results": [],
                "execution_time_ms": 0,
                "stdout": "",
                "stderr": err,
                "error_message": err,
            }

        harness_code = self._build_test_harness(
            language=language,
            user_code=code,
            function_name=function_name,
            param_names=param_names,
            param_types=param_types,
            return_type=return_type,
            test_cases=test_cases,
        )
        # Validate harness static checks only for user code (already validated above!)
        exec_res = (
            self._run_in_docker(language, harness_code, "")
            if self._mode == "docker"
            else self._run_local_restricted(language, harness_code, "", skip_static=True)
        )

        hidden_total = sum(1 for t in test_cases if t.get("is_hidden"))
        if exec_res.status == "execution_unavailable":
            return {
                "status": "evaluation_unavailable",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": exec_res.stdout,
                "stderr": exec_res.stderr,
                "error_message": exec_res.blocked_reason or "Runtime unavailable.",
            }
        if exec_res.status == "time_limit_exceeded":
            return {
                "status": "time_limit_exceeded",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": "",
                "stderr": exec_res.stderr,
                "error_message": "Time limit exceeded.",
            }
        if exec_res.status == "memory_limit_exceeded":
            return {
                "status": "memory_limit_exceeded",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": "",
                "stderr": exec_res.stderr,
                "error_message": "Memory limit exceeded.",
            }
        if exec_res.status == "compilation_error":
            return {
                "status": "compilation_error",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": "",
                "stderr": exec_res.stderr,
                "error_message": exec_res.stderr or "Compilation failed.",
            }
        if not exec_res.accepted:
            return {
                "status": "runtime_error",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": exec_res.stdout,
                "stderr": exec_res.stderr,
                "error_message": exec_res.stderr or "Runtime execution failed.",
            }

        # Parse JSON output lines from the harness
        try:
            last_line = [ln for ln in exec_res.stdout.strip().splitlines() if ln.strip()][-1]
            results_raw = json.loads(last_line)
            if not isinstance(results_raw, list):
                raise TypeError("Harness did not output list")
        except (IndexError, ValueError, TypeError) as exc:
            return {
                "status": "runtime_error",
                "passed_count": 0,
                "total_count": len(test_cases),
                "hidden_passed_count": 0,
                "hidden_total_count": hidden_total,
                "public_results": [],
                "execution_time_ms": exec_res.execution_time_ms,
                "stdout": exec_res.stdout,
                "stderr": exec_res.stderr,
                "error_message": f"Invalid evaluation output: {exc}",
            }

        passed_count = 0
        hidden_passed = 0
        public_results: list[dict[str, Any]] = []
        any_runtime_err = False

        for idx, (tc, item) in enumerate(zip(test_cases, results_raw)):
            passed = bool(item.get("passed"))
            err_msg = item.get("error")
            if err_msg:
                any_runtime_err = True
            if passed:
                passed_count += 1
                if tc.get("is_hidden"):
                    hidden_passed += 1
            if not tc.get("is_hidden"):
                public_results.append(
                    {
                        "case_index": idx,
                        "is_hidden": False,
                        "passed": passed,
                        "input": tc["input_data"],
                        "expected_output": tc["expected_output"],
                        "actual_output": item.get("actual"),
                        "error": err_msg,
                    }
                )

        if passed_count == len(test_cases):
            status = "accepted"
        elif any_runtime_err and passed_count == 0:
            status = "runtime_error"
        else:
            status = "wrong_answer"

        return {
            "status": status,
            "passed_count": passed_count,
            "total_count": len(test_cases),
            "hidden_passed_count": hidden_passed,
            "hidden_total_count": hidden_total,
            "public_results": public_results,
            "execution_time_ms": exec_res.execution_time_ms,
            "stdout": "",
            "stderr": exec_res.stderr,
            "error_message": None if status == "accepted" else (public_results[0]["error"] if public_results and public_results[0].get("error") else None),
        }

    def _validate_static(self, language: SupportedLang, code: str) -> str | None:
        if language == "python":
            return _validate_python_ast(code, require_binary_search=False)
        if language == "javascript":
            err = _validate_js(code)
            if err:
                return err
            if _JS_BYPASS_RE.search(code):
                return "Global object reflection / dynamic import is disabled in the sandbox."
            return None
        if language == "cpp":
            err = _validate_cpp(code)
            if err:
                return err
            if _CPP_OBFUSCATION_RE.search(code):
                return "Preprocessor token pasting / attributes / pragmas are disabled in the C++ sandbox."
            return None
        if language == "java":
            if _JAVA_UNICODE_ESCAPE_RE.search(code):
                return "Unicode escapes are disabled in the Java sandbox."
            # Allow method snippets without full Main class in practice harness if needed,
            # while standalone code/run requires Main when run directly
            for pattern, reason in (
                (re.compile(r"\bjava\.(io\.File|nio\.file|net|lang\.Runtime|lang\.Process|lang\.reflect|security)\b"), "Restricted Java package referenced."),
                (re.compile(r"\b(ProcessBuilder|Runtime\.getRuntime|System\.getenv|System\.getProperty|ScriptEngine|Class\.forName|URLClassLoader|Thread)\b"), "System/process/network/reflection APIs are disabled in Java sandbox."),
            ):
                if pattern.search(code):
                    return reason
            return None
        return f"Unsupported language: {language}"

    def _run_in_docker(
        self,
        language: SupportedLang,
        code: str,
        stdin_data: str,
    ) -> CodeExecutionResponse:
        docker_bin = shutil.which("docker")
        if not docker_bin:
            return CodeExecutionResponse(
                language=language,
                status="execution_unavailable",
                accepted=False,
                isolation_level="docker",
                blocked_reason="Docker daemon/CLI not available on host.",
            )
        payload = json.dumps(
            {
                "language": language,
                "code": code,
                "stdin": stdin_data,
                "timeout": self._timeout,
            }
        )
        cmd = [
            docker_bin,
            "run",
            "--rm",
            "-i",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=64",
            "--memory=256m",
            "--cpus=0.5",
            "--tmpfs",
            "/tmp:rw,exec,nosuid,nodev,size=32m",
            self._docker_image,
            "python3",
            "-I",
            "-c",
            _DOCKER_SANDBOX_RUNNER,
        ]
        start = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                env=_docker_cli_env(),
                input=payload,
                capture_output=True,
                text=True,
                timeout=max(self._timeout + 12.0, 16.0),
                check=False,
            )
        except subprocess.TimeoutExpired:
            elapsed = int((time.monotonic() - start) * 1000)
            return CodeExecutionResponse(
                language=language,
                status="time_limit_exceeded",
                accepted=False,
                isolation_level="docker",
                stderr="Execution timed out.",
                execution_time_ms=elapsed,
                timed_out=True,
            )

        elapsed = int((time.monotonic() - start) * 1000)
        if proc.returncode != 0 and not proc.stdout.strip():
            err_msg = _truncate(proc.stderr.strip()) or "Docker sandbox container failed to start."
            if proc.returncode == 137 or "OOM" in err_msg:
                return CodeExecutionResponse(
                    language=language,
                    status="memory_limit_exceeded",
                    accepted=False,
                    isolation_level="docker",
                    stderr=err_msg,
                    exit_code=proc.returncode,
                    execution_time_ms=elapsed,
                )
            return CodeExecutionResponse(
                language=language,
                status="execution_unavailable",
                accepted=False,
                isolation_level="docker",
                blocked_reason=err_msg,
                stderr=err_msg,
                exit_code=proc.returncode,
                execution_time_ms=elapsed,
            )

        try:
            res = json.loads(proc.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError, TypeError):
            return CodeExecutionResponse(
                language=language,
                status="runtime_error" if proc.returncode != 0 else "completed",
                accepted=(proc.returncode == 0),
                isolation_level="docker",
                stdout=_truncate(proc.stdout),
                stderr=_truncate(proc.stderr),
                exit_code=proc.returncode,
                execution_time_ms=elapsed,
            )

        phase = res.get("phase")
        rc = int(res.get("rc", 1))
        stdout_text = _truncate(str(res.get("stdout", "")))
        stderr_text = _truncate(str(res.get("stderr", "")))
        timed_out = bool(res.get("timed_out", False))

        if phase == "compile" and rc != 0:
            return CodeExecutionResponse(
                language=language,
                status="compilation_error",
                accepted=False,
                isolation_level="docker",
                stdout=stdout_text,
                stderr=stderr_text or "Compilation failed.",
                exit_code=rc,
                execution_time_ms=elapsed,
            )
        if timed_out or rc == -signal.SIGXCPU:
            return CodeExecutionResponse(
                language=language,
                status="time_limit_exceeded",
                accepted=False,
                isolation_level="docker",
                stdout=stdout_text,
                stderr="Execution timed out.",
                exit_code=rc,
                execution_time_ms=elapsed,
                timed_out=True,
            )
        if rc == 137 or "MemoryError" in stderr_text or "OutOfMemoryError" in stderr_text or "bad_alloc" in stderr_text:
            return CodeExecutionResponse(
                language=language,
                status="memory_limit_exceeded",
                accepted=False,
                isolation_level="docker",
                stdout=stdout_text,
                stderr=stderr_text,
                exit_code=rc,
                execution_time_ms=elapsed,
            )

        return CodeExecutionResponse(
            language=language,
            status="completed" if rc == 0 else "runtime_error",
            accepted=(rc == 0),
            isolation_level="docker",
            stdout=stdout_text,
            stderr=stderr_text,
            exit_code=rc,
            execution_time_ms=elapsed,
        )

    def _run_local_restricted(
        self,
        language: SupportedLang,
        code: str,
        stdin_data: str,
        *,
        skip_static: bool = False,
    ) -> CodeExecutionResponse:
        if language == "python":
            if not skip_static:
                try:
                    ast.parse(code)
                except SyntaxError as exc:
                    return CodeExecutionResponse(
                        language=language,
                        status="runtime_error",
                        accepted=False,
                        isolation_level="local_restricted",
                        stderr=f"SyntaxError: {exc}",
                    )
            wrapper = self._python_isolated_wrapper(code, stdin_data)
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                script = tmp / "main.py"
                script.write_text(wrapper, encoding="utf-8")
                return self._exec_subprocess(
                    [sys.executable, "-I", str(script)],
                    cwd=tmp,
                    stdin_data="",
                    language="python",
                    isolation="local_restricted",
                )

        if language == "javascript":
            node_bin = shutil.which("node")
            if not node_bin:
                return CodeExecutionResponse(
                    language=language,
                    status="execution_unavailable",
                    accepted=False,
                    isolation_level="local_restricted",
                    blocked_reason="Node.js runtime not installed.",
                )
            with tempfile.TemporaryDirectory() as tmpdir:
                return self._exec_subprocess(
                    [node_bin, "--permission", "--max-old-space-size=128", "-e", code],
                    cwd=Path(tmpdir),
                    stdin_data=stdin_data,
                    language="javascript",
                    isolation="local_restricted",
                )

        if language == "cpp":
            gpp = shutil.which("g++")
            if not gpp:
                return CodeExecutionResponse(
                    language=language,
                    status="execution_unavailable",
                    accepted=False,
                    isolation_level="local_restricted",
                    blocked_reason="g++ compiler not installed.",
                )
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                src, exe = tmp / "main.cpp", tmp / "main_bin"
                src.write_text(code, encoding="utf-8")
                comp = subprocess.run(
                    [gpp, "-std=c++17", "-O2", str(src), "-o", str(exe)],
                    cwd=str(tmp),
                    env=_safe_env(),
                    capture_output=True,
                    text=True,
                    timeout=8.0,
                    check=False,
                )
                if comp.returncode != 0:
                    return CodeExecutionResponse(
                        language="cpp",
                        status="compilation_error",
                        accepted=False,
                        isolation_level="local_restricted",
                        stderr=_truncate(comp.stderr),
                        exit_code=comp.returncode,
                    )
                return self._exec_subprocess(
                    [str(exe)],
                    cwd=tmp,
                    stdin_data=stdin_data,
                    language="cpp",
                    isolation="local_restricted",
                )

        if language == "java":
            if not skip_static:
                err = _validate_java(code)
                if err:
                    return CodeExecutionResponse(
                        language="java",
                        status="blocked",
                        accepted=False,
                        isolation_level="local_restricted",
                        blocked_reason=err,
                        stderr=err,
                    )
            javac, java = shutil.which("javac"), shutil.which("java")
            if not javac or not java:
                return CodeExecutionResponse(
                    language="java",
                    status="execution_unavailable",
                    accepted=False,
                    isolation_level="local_restricted",
                    blocked_reason="Java runtime not installed.",
                )
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                src = tmp / "Main.java"
                src.write_text(code, encoding="utf-8")
                comp = subprocess.run(
                    [javac, str(src)],
                    cwd=str(tmp),
                    env=_safe_env(),
                    capture_output=True,
                    text=True,
                    timeout=8.0,
                    check=False,
                )
                if comp.returncode != 0:
                    return CodeExecutionResponse(
                        language="java",
                        status="compilation_error",
                        accepted=False,
                        isolation_level="local_restricted",
                        stderr=_truncate(comp.stderr),
                        exit_code=comp.returncode,
                    )
                return self._exec_subprocess(
                    [java, "-Xmx128m", "-cp", str(tmp), "Main"],
                    cwd=tmp,
                    stdin_data=stdin_data,
                    language="java",
                    isolation="local_restricted",
                )

        return CodeExecutionResponse(
            language=language,
            status="execution_unavailable",
            accepted=False,
            isolation_level="local_restricted",
            blocked_reason="Unsupported language.",
        )

    def _exec_subprocess(
        self,
        cmd: list[str],
        *,
        cwd: Path,
        stdin_data: str,
        language: SupportedLang,
        isolation: ExecutionMode,
    ) -> CodeExecutionResponse:
        start = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(cwd),
                env=_safe_env(),
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=self._timeout,
                preexec_fn=_apply_strict_limits if isolation == "local_restricted" else None,
                check=False,
            )
            elapsed = int((time.monotonic() - start) * 1000)
            stderr_text = _truncate(proc.stderr)
            if proc.returncode == 0:
                status = "completed"
            elif proc.returncode == -signal.SIGXCPU:
                status = "time_limit_exceeded"
            elif "MemoryError" in stderr_text or "OutOfMemoryError" in stderr_text or "bad_alloc" in stderr_text:
                status = "memory_limit_exceeded"
            else:
                status = "runtime_error"

            return CodeExecutionResponse(
                language=language,
                status=status,  # type: ignore[arg-type]
                accepted=(proc.returncode == 0),
                isolation_level=isolation,
                stdout=_truncate(proc.stdout),
                stderr=stderr_text if status != "time_limit_exceeded" else "CPU time limit exceeded.",
                exit_code=proc.returncode,
                execution_time_ms=elapsed,
                timed_out=(status == "time_limit_exceeded"),
            )
        except subprocess.TimeoutExpired:
            elapsed = int((time.monotonic() - start) * 1000)
            return CodeExecutionResponse(
                language=language,
                status="time_limit_exceeded",
                accepted=False,
                isolation_level=isolation,
                stderr="Execution timed out.",
                execution_time_ms=elapsed,
                timed_out=True,
            )

    def _python_isolated_wrapper(self, code: str, stdin_data: str) -> str:
        return f"""
import json, math, collections, heapq, bisect, itertools, functools, typing
_ALLOWED_IMPORTS = {{
    "math": math, "collections": collections, "heapq": heapq,
    "bisect": bisect, "itertools": itertools, "functools": functools, "typing": typing,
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
    "__import__": _safe_import, "abs": abs, "all": all, "any": any, "bool": bool,
    "chr": chr, "dict": dict, "enumerate": enumerate, "filter": filter, "float": float,
    "input": _safe_input, "int": int, "isinstance": isinstance, "len": len, "list": list, "map": map,
    "max": max, "min": min, "ord": ord, "pow": pow, "print": print, "range": range,
    "reversed": reversed, "round": round, "set": set, "sorted": sorted,
    "str": str, "sum": sum, "tuple": tuple, "zip": zip,
    "Exception": Exception, "ValueError": ValueError, "IndexError": IndexError,
    "KeyError": KeyError, "NameError": NameError, "TypeError": TypeError,
    "ZeroDivisionError": ZeroDivisionError, "RecursionError": RecursionError,
    "EOFError": EOFError, "MemoryError": MemoryError,
}}
ns = {{"__builtins__": SAFE_BUILTINS}}
exec(compile({json.dumps(code)}, "<sandbox>", "exec"), ns, ns)
"""

    def _build_test_harness(
        self,
        *,
        language: SupportedLang,
        user_code: str,
        function_name: str,
        param_names: list[str],
        param_types: dict[str, str],
        return_type: str,
        test_cases: list[dict[str, Any]],
    ) -> str:
        cases_payload = [
            {"input": tc["input_data"], "expected": tc["expected_output"]}
            for tc in test_cases
        ]
        if language == "python":
            return (
                user_code
                + "\n\n"
                + f"""
_cases = {json.dumps(cases_payload)}
try:
    _fn = {function_name}
except NameError:
    raise NameError("Required function `{function_name}` is not defined.")
_results = []
for _c in _cases:
    try:
        _args = [_c["input"][p] for p in {json.dumps(param_names)}]
        _actual = _fn(*_args)
        _results.append({{"passed": _actual == _c["expected"], "actual": _actual, "error": None}})
    except Exception as _exc:
        _results.append({{"passed": False, "actual": None, "error": str(_exc)}})
import json as _json_out  # fallback safe serializer below
"""
            ).replace(
                'import json as _json_out  # fallback safe serializer below',
                # Use minimal manual JSON serializer since json is not in _ALLOWED_IMPORTS
                """def _to_json(v):
    if v is None: return "null"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return str(v)
    if isinstance(v, str):
        esc = v.replace("\\\\", "\\\\\\\\").replace('"', '\\\\"').replace("\\n", "\\\\n")
        return '"' + esc + '"'
    if isinstance(v, (list, tuple)): return "[" + ",".join(_to_json(x) for x in v) + "]"
    if isinstance(v, dict): return "{" + ",".join(_to_json(str(k)) + ":" + _to_json(val) for k, val in v.items()) + "}"
    return _to_json(str(v))
print(_to_json(_results))""",
            )

        if language == "javascript":
            return (
                user_code
                + "\n\n"
                + f"""
const __cases = {json.dumps(cases_payload)};
const __pnames = {json.dumps(param_names)};
if (typeof {function_name} !== "function") {{
  throw new Error("Required function `{function_name}` is not defined.");
}}
const __results = __cases.map((c) => {{
  try {{
    const args = __pnames.map((p) => c.input[p]);
    const actual = {function_name}(...args);
    const passed = JSON.stringify(actual) === JSON.stringify(c.expected);
    return {{ passed, actual, error: null }};
  }} catch (err) {{
    return {{ passed: false, actual: null, error: String(err) }};
  }}
}});
console.log(JSON.stringify(__results));
"""
            )

        if language == "cpp":
            return self._build_cpp_harness(
                user_code=user_code,
                function_name=function_name,
                param_names=param_names,
                param_types=param_types,
                return_type=return_type,
                cases=cases_payload,
            )

        return self._build_java_harness(
            user_code=user_code,
            function_name=function_name,
            param_names=param_names,
            param_types=param_types,
            return_type=return_type,
            cases=cases_payload,
        )

    def _cpp_literal(self, val: Any, ptype: str) -> str:
        if ptype == "int":
            return str(int(val))
        if ptype == "bool":
            return "true" if val else "false"
        if ptype == "str":
            return json.dumps(str(val))
        if ptype == "int[]":
            return "vector<int>{" + ", ".join(str(int(x)) for x in val) + "}"
        if ptype == "str[]":
            return "vector<string>{" + ", ".join(json.dumps(str(x)) for x in val) + "}"
        if ptype == "int[][]":
            inner = ", ".join("{" + ", ".join(str(int(y)) for y in row) + "}" for row in val)
            return "vector<vector<int>>{" + inner + "}"
        return json.dumps(val)

    def _build_cpp_harness(
        self,
        *,
        user_code: str,
        function_name: str,
        param_names: list[str],
        param_types: dict[str, str],
        return_type: str,
        cases: list[dict[str, Any]],
    ) -> str:
        lines = [
            "#include <iostream>",
            "#include <vector>",
            "#include <string>",
            "#include <algorithm>",
            "#include <unordered_map>",
            "#include <unordered_set>",
            "#include <stack>",
            "#include <queue>",
            "#include <climits>",
            "using namespace std;",
            "",
            user_code,
            "",
            "int main() {",
            '    cout << "[";',
        ]
        for idx, c in enumerate(cases):
            args_cpp = ", ".join(self._cpp_literal(c["input"][p], param_types[p]) for p in param_names)
            exp_cpp = self._cpp_literal(c["expected"], return_type)
            if idx > 0:
                lines.append('    cout << ",";')
            lines.append("    {")
            lines.append(f"        auto actual = {function_name}({args_cpp});")
            lines.append(f"        auto expected = {exp_cpp};")
            lines.append("        bool ok = (actual == expected);")
            lines.append('        cout << "{\\"passed\\":" << (ok ? "true" : "false") << ",\\"actual\\":null,\\"error\\":null}";')
            lines.append("    }")
        lines.append('    cout << "]" << endl;')
        lines.append("    return 0;")
        lines.append("}")
        return "\n".join(lines)

    def _java_literal(self, val: Any, ptype: str) -> str:
        if ptype == "int":
            return str(int(val))
        if ptype == "bool":
            return "true" if val else "false"
        if ptype == "str":
            return json.dumps(str(val))
        if ptype == "int[]":
            return "new int[]{" + ", ".join(str(int(x)) for x in val) + "}"
        if ptype == "str[]":
            return "new String[]{" + ", ".join(json.dumps(str(x)) for x in val) + "}"
        if ptype == "int[][]":
            inner = ", ".join("{" + ", ".join(str(int(y)) for y in row) + "}" for row in val)
            return "new int[][]{" + inner + "}"
        return json.dumps(val)

    def _build_java_harness(
        self,
        *,
        user_code: str,
        function_name: str,
        param_names: list[str],
        param_types: dict[str, str],
        return_type: str,
        cases: list[dict[str, Any]],
    ) -> str:
        # Strip outer class Main if user supplied it, or wrap method inside Main
        body = user_code.strip()
        if "class Main" in body:
            # Assume user defined static method inside Main; inject runner or keep simple
            pass
        lines = [
            "import java.util.*;",
            "public class Main {",
            "    " + body.replace("\n", "\n    "),
            "    public static void main(String[] args) {",
            '        System.out.print("[");',
        ]
        for idx, c in enumerate(cases):
            args_java = ", ".join(self._java_literal(c["input"][p], param_types[p]) for p in param_names)
            exp_java = self._java_literal(c["expected"], return_type)
            if idx > 0:
                lines.append('        System.out.print(",");')
            lines.append("        {")
            if return_type in {"int", "bool"}:
                jtype = "int" if return_type == "int" else "boolean"
                lines.append(f"            {jtype} actual = {function_name}({args_java});")
                lines.append(f"            {jtype} expected = {exp_java};")
                lines.append("            boolean ok = (actual == expected);")
            elif return_type == "int[]":
                lines.append(f"            int[] actual = {function_name}({args_java});")
                lines.append(f"            int[] expected = {exp_java};")
                lines.append("            boolean ok = Arrays.equals(actual, expected);")
            else:
                lines.append(f"            int[][] actual = {function_name}({args_java});")
                lines.append(f"            int[][] expected = {exp_java};")
                lines.append("            boolean ok = Arrays.deepEquals(actual, expected);")
            lines.append('            System.out.print("{\\"passed\\":" + (ok ? "true" : "false") + ",\\"actual\\":null,\\"error\\":null}");')
            lines.append("        }")
        lines.append('        System.out.println("]");')
        lines.append("    }")
        lines.append("}")
        return "\n".join(lines)
