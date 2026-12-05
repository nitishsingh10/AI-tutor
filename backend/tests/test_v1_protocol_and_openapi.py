"""Contract tests for /api/v1 envelope, error sanitization, Swagger docs, and OpenAPI YAML consistency."""

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from tests.v1_helpers import make_v1_app


def test_health_and_config_envelope_and_no_secret_leaks(tmp_path):
    app = make_v1_app(tmp_path, code_execution_mode="disabled")
    client = TestClient(app)

    health = client.get("/api/v1/health", headers={"X-Request-ID": "req_custom_123"})
    assert health.status_code == 200
    assert health.headers["X-Request-ID"] == "req_custom_123"
    hbody = health.json()
    assert hbody["success"] is True
    assert hbody["meta"]["request_id"] == "req_custom_123"
    assert hbody["meta"]["timestamp"].endswith("Z")
    assert hbody["data"]["status"] == "ok"
    assert hbody["data"]["database"]["status"] == "ready"
    assert hbody["data"]["curriculum_topics_count"] >= 140
    assert "secret" not in str(hbody).lower()
    assert "api_key" not in str(hbody).lower()

    cfg = client.get("/api/v1/config")
    assert cfg.status_code == 200
    cdata = cfg.json()["data"]
    assert cdata["api_version"] == "v1"
    assert cdata["featured_topic_id"] == "binary_search"
    assert cdata["streaming_protocols"] == {"sse": True, "websocket": False}
    assert set(cdata["learning_modes"]) == {
        "teaching",
        "guided",
        "practice",
        "debugging",
        "revision",
        "deep_dive",
    }


def test_validation_and_not_found_errors_follow_standard_envelope(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    not_found = client.get("/api/v1/topics/nonexistent_topic_xyz")
    assert not_found.status_code == 404
    err = not_found.json()
    assert err["success"] is False
    assert err["error"]["code"] == "NOT_FOUND"
    assert err["meta"]["request_id"].startswith("req_")

    bad_page = client.get("/api/v1/topics?page=0")
    assert bad_page.status_code == 422
    verr = bad_page.json()
    assert verr["success"] is False
    assert verr["error"]["code"] == "VALIDATION_ERROR"
    assert len(verr["error"]["details"]) >= 1


def test_openapi_endpoints_and_yaml_contract_match_live_app(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    live_openapi = client.get("/openapi.json").json()

    yaml_path = Path(__file__).resolve().parents[2] / "docs" / "openapi.yaml"
    assert yaml_path.exists(), "docs/openapi.yaml must exist"
    spec = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))

    assert set(spec["paths"].keys()) == set(live_openapi["paths"].keys())
    for path, path_item in live_openapi["paths"].items():
        assert set(spec["paths"][path].keys()) == set(path_item.keys())
        assert path.startswith("/api/v1/")
