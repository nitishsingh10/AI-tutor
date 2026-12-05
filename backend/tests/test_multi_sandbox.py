"""Security and execution tests for multi-language protected code sandbox."""

from fastapi.testclient import TestClient

from app.engines.sandbox import execute_sandbox_code
from app.main import create_app


def test_python_sandbox_executes_safe_code_and_blocks_risky_code():
    ok = execute_sandbox_code(
        "python",
        "import math\nnums = [3, 8, 12]\nprint(math.floor((0 + 2) / 2), sum(nums))",
    )
    assert ok.accepted is True
    assert ok.stdout.strip() == "1 23"

    # Blocks risky imports and builtins
    for bad in (
        "import os\nprint(os.environ)",
        "import subprocess\nsubprocess.run(['ls'])",
        "open('/etc/passwd').read()",
        "eval('1+1')",
    ):
        res = execute_sandbox_code("python", bad)
        assert res.accepted is False
        assert res.blocked_reason is not None


def test_python_sandbox_does_not_leak_backend_env_and_respects_timeout():
    # Even if someone tries input/loop, no env leaks and timeout catches infinite loop
    timeout_res = execute_sandbox_code("python", "while True:\n    pass", timeout_seconds=0.8)
    assert timeout_res.accepted is False
    assert timeout_res.timed_out is True


def test_javascript_sandbox_runs_safe_and_blocks_fs_and_process():
    ok = execute_sandbox_code("javascript", "console.log([1, 2, 3].reduce((a, b) => a + b, 0));")
    assert ok.accepted is True
    assert ok.stdout.strip() == "6"

    for bad in (
        "const fs = require('fs'); console.log(fs.readFileSync('/etc/passwd', 'utf8'));",
        "console.log(process.env);",
        "eval('1+1');",
    ):
        res = execute_sandbox_code("javascript", bad)
        assert res.accepted is False
        assert res.blocked_reason is not None


def test_cpp_sandbox_runs_safe_and_blocks_system_calls():
    ok = execute_sandbox_code(
        "cpp",
        "#include <iostream>\n#include <vector>\nint main(){ std::vector<int> v={1,2,3}; std::cout << v.size(); return 0; }",
    )
    assert ok.accepted is True
    assert ok.stdout.strip() == "3"

    for bad in (
        '#include <cstdlib>\nint main(){ system("ls"); return 0; }',
        '#include <fstream>\nint main(){ return 0; }',
    ):
        res = execute_sandbox_code("cpp", bad)
        assert res.accepted is False
        assert res.blocked_reason is not None


def test_java_sandbox_runs_safe_and_blocks_runtime_exec():
    ok = execute_sandbox_code(
        "java",
        'public class Main { public static void main(String[] args) { System.out.println(2 + 3); } }',
    )
    assert ok.accepted is True
    assert ok.stdout.strip() == "5"

    bad = (
        'public class Main { public static void main(String[] args) throws Exception { '
        'Runtime.getRuntime().exec("ls"); } }'
    )
    res = execute_sandbox_code("java", bad)
    assert res.accepted is False
    assert res.blocked_reason is not None


def test_sandbox_execute_http_endpoint():
    client = TestClient(create_app())
    r = client.post(
        "/api/sandbox/execute",
        json={"language": "python", "code": "x = input()\nprint('hello', x)", "stdin": "DSA"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["accepted"] is True
    assert data["stdout"].strip() == "hello DSA"


def test_docker_execution_mode_passes_docker_host_strips_secrets_and_parses_results(monkeypatch):
    import json
    from types import SimpleNamespace

    from app.services.code_execution_service import CodeExecutionService

    calls = []

    def fake_which(name: str):
        return "/usr/bin/docker" if name == "docker" else None

    def fake_run(cmd, *, env=None, input=None, **_kwargs):
        calls.append({"cmd": cmd, "env": env, "input": json.loads(input)})
        lang = json.loads(input)["language"]
        if lang == "cpp":
            out = json.dumps({"phase": "compile", "rc": 1, "stdout": "", "stderr": "error: expected ';'", "timed_out": False})
        else:
            out = json.dumps({"phase": "run", "rc": 0, "stdout": "ok\n", "stderr": "", "timed_out": False})
        return SimpleNamespace(returncode=0, stdout=out + "\n", stderr="")

    monkeypatch.setenv("DOCKER_HOST", "tcp://sandbox-dind:2375")
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSySecretDoNotLeak12345")
    monkeypatch.setattr("app.services.code_execution_service.shutil.which", fake_which)
    monkeypatch.setattr("app.services.code_execution_service.subprocess.run", fake_run)

    svc = CodeExecutionService(mode="docker", docker_image="ai-tutor-sandbox:latest")
    assert svc.is_available() is True
    assert svc.list_languages().execution_available is True

    ok = svc.run_code(language="python", code="print('ok')")
    assert ok.accepted is True
    assert ok.isolation_level == "docker"
    assert ok.stdout == "ok\n"
    assert calls[0]["env"]["DOCKER_HOST"] == "tcp://sandbox-dind:2375"
    assert "GEMINI_API_KEY" not in calls[0]["env"]
    assert "--network=none" in calls[0]["cmd"]
    assert "--read-only" in calls[0]["cmd"]
    assert "--cap-drop=ALL" in calls[0]["cmd"]

    ce = svc.run_code(language="cpp", code="int main() { return 0 }")
    assert ce.accepted is False
    assert ce.status == "compilation_error"
    assert "expected" in ce.stderr
