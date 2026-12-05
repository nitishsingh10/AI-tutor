"""Tests for full DSA curriculum discovery, Binary Search priority, prerequisites, and lessons."""

from fastapi.testclient import TestClient

from tests.v1_helpers import auth_guest, make_v1_app


def test_curriculum_categories_topics_and_binary_search_featured(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    cats = client.get("/api/v1/categories").json()["data"]
    assert len(cats) == 14
    cat_ids = {c["category_id"] for c in cats}
    assert {
        "foundations",
        "arrays_strings",
        "searching",
        "sorting",
        "hashing",
        "linked_lists",
        "stacks_queues",
        "trees",
        "heaps",
        "graphs",
        "greedy",
        "backtracking",
        "dynamic_programming",
        "tries_advanced",
    } == cat_ids

    # Default recommended sorting puts Binary Search first
    topics_res = client.get("/api/v1/topics?page=1&page_size=20").json()
    assert topics_res["meta"]["pagination"]["total_items"] >= 140
    assert topics_res["data"][0]["topic_id"] == "binary_search"
    assert topics_res["data"][0]["is_featured"] is True
    assert topics_res["data"][0]["implementation_status"] == "full"
    assert topics_res["data"][0]["capabilities"]["deterministic_verification"] is True

    # Filter by category & difficulty & search
    dp_topics = client.get("/api/v1/topics?category=dynamic_programming&page_size=50").json()["data"]
    assert len(dp_topics) >= 14
    searched = client.get("/api/v1/topics?search=Dijkstra").json()["data"]
    assert any(t["topic_id"] == "dijkstras_algorithm" for t in searched)


def test_topic_prerequisites_learning_path_and_structured_lesson(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    detail = client.get("/api/v1/topics/binary_search").json()["data"]
    assert len(detail["learning_objectives"]) >= 3
    assert len(detail["prerequisites"]) >= 2

    prereqs = client.get("/api/v1/topics/binary_search/prerequisites").json()["data"]
    assert {p["topic_id"] for p in prereqs} >= {"arrays", "linear_search"}

    lp = client.get("/api/v1/topics/binary_search/learning-path").json()["data"]
    assert lp["target_topic_id"] == "binary_search"
    relations = [n["relation"] for n in lp["nodes"]]
    assert "prerequisite" in relations and "target" in relations

    lessons = client.get("/api/v1/topics/binary_search/lessons").json()["data"]
    assert len(lessons) >= 1
    lesson_id = lessons[0]["lesson_id"]

    lesson = client.get(f"/api/v1/lessons/{lesson_id}").json()["data"]
    kinds = {s["kind"] for s in lesson["sections"]}
    assert {"what", "why", "internals", "when_to_use", "complexity", "common_mistakes", "application"} <= kinds
    assert set(lesson["code_blocks"].keys()) == {"python", "javascript", "cpp", "java"}
    assert len(lesson["examples"]) >= 1
    assert len(lesson["knowledge_checks"]) >= 2


def test_catalog_only_topics_declare_honest_capabilities_and_reject_simulation(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    ternary = client.get("/api/v1/topics/ternary_search").json()["data"]
    assert ternary["implementation_status"] == "catalog_only"
    assert ternary["capabilities"]["simulator"] is False
    assert ternary["capabilities"]["lesson"] is False
    assert ternary["capabilities"]["practice_problems"] is False
    assert ternary["capabilities"]["tutor"] is True

    # Topic visualization honestly reports unsupported
    viz = client.get("/api/v1/topics/ternary_search/visualization").json()["data"]
    assert viz["supported"] is False

    # Starting a simulation for an unimplemented simulator must fail cleanly (not fake it)
    _, headers = auth_guest(client)
    sim_err = client.post("/api/v1/simulations", headers=headers, json={"topic_id": "ternary_search"})
    assert sim_err.status_code == 422
    assert sim_err.json()["error"]["code"] == "SIMULATOR_NOT_SUPPORTED"


def test_all_graph_topics_have_lessons_and_full_graph_simulators(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    graphs = client.get("/api/v1/topics?category=graphs&page_size=50").json()["data"]
    assert len(graphs) == 18
    assert all(t["implementation_status"] in {"full", "guided"} for t in graphs)
    assert all(t["capabilities"]["lesson"] is True for t in graphs)

    full_graphs = [t for t in graphs if t["implementation_status"] == "full"]
    assert len(full_graphs) == 12
    for t in full_graphs:
        assert t["capabilities"]["simulator"] is True
        assert t["capabilities"]["practice_problems"] is True
        viz = client.get(f"/api/v1/topics/{t['topic_id']}/visualization").json()["data"]
        assert viz["supported"] is True
        assert viz["sample_trace"]["total_steps"] >= 1
