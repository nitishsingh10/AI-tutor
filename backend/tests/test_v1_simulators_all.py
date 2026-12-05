"""Tests for all 27 deterministic simulators, step/reset APIs, input validation, and verification correctness."""

from fastapi.testclient import TestClient

from app.modules.dsa_catalog.custom import create_custom_dsa_module
from app.modules.dsa_catalog.modules import build_two_pointers_module
from app.simulators import create_default_simulator_registry
from tests.v1_helpers import auth_guest, make_v1_app


def test_all_registered_simulators_execute_deterministically_with_valid_traces(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)
    reg = create_default_simulator_registry()
    _, headers = auth_guest(client)

    for alg_id in reg.list_supported_algorithms():
        created = client.post(
            "/api/v1/simulations",
            headers=headers,
            json={"algorithm_id": alg_id},
        )
        assert created.status_code == 201, f"Failed for {alg_id}: {created.text}"
        trace = created.json()["data"]
        assert trace["algorithm_id"] == alg_id
        assert trace["total_steps"] >= 1
        assert trace["current_step"] == 0
        assert trace["completion_status"] == "ready"
        assert trace["is_deterministic"] is True
        assert trace["complexity_metadata"]["time_worst"]


def test_binary_search_simulation_step_reset_and_validation(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)
    _, headers = auth_guest(client)

    # Reject unsorted input for Binary Search
    bad = client.post(
        "/api/v1/simulations",
        headers=headers,
        json={"topic_id": "binary_search", "input_data": {"array": [10, 2, 30], "target": 10}},
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "VALIDATION_ERROR"

    # Valid custom sorted input
    sim = client.post(
        "/api/v1/simulations",
        headers=headers,
        json={"topic_id": "binary_search", "input_data": {"array": [3, 8, 12, 17, 23, 31, 38, 42, 56], "target": 31}},
    ).json()["data"]
    sim_id = sim["simulation_id"]
    assert sim["total_steps"] == 3
    assert sim["current_step"] == 0

    s1 = client.post(f"/api/v1/simulations/{sim_id}/step", headers=headers, json={"direction": "forward"}).json()["data"]
    assert s1["current_step"] == 1
    assert s1["variables"]["mid"] == 4
    assert s1["variables"]["mid_value"] == 23
    assert s1["completion_status"] == "in_progress"

    s3 = client.post(
        f"/api/v1/simulations/{sim_id}/step",
        headers=headers,
        json={"direction": "goto", "step_index": 3},
    ).json()["data"]
    assert s3["current_step"] == 3
    assert s3["variables"]["mid"] == 5
    assert s3["variables"]["found"] is True
    assert s3["is_completed"] is True

    back = client.post(f"/api/v1/simulations/{sim_id}/step", headers=headers, json={"direction": "backward"}).json()["data"]
    assert back["current_step"] == 2

    reset = client.post(f"/api/v1/simulations/{sim_id}/reset", headers=headers).json()["data"]
    assert reset["current_step"] == 0
    assert reset["completion_status"] == "ready"


def test_generic_and_custom_modules_do_not_falsely_report_verified_true():
    tp = build_two_pointers_module()
    res_tp = tp.verify_claims({"left": 0, "right": 5})
    assert res_tp["verified"] is False

    custom = create_custom_dsa_module("Explain Dijkstra's algorithm on a weighted graph.", "Dijkstra")
    res_custom = custom.verify_claims({"anything": 123})
    assert res_custom["verified"] is False
