"""Tests for authentication, persistent sessions, and strict user ownership enforcement."""

from fastapi.testclient import TestClient

from tests.v1_helpers import auth_guest, make_v1_app


def test_register_login_and_auth_guards(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    # Unauthenticated private route rejected
    assert client.get("/api/v1/sessions").status_code == 401
    assert client.get("/api/v1/users/me/progress").status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "grace_hopper",
            "email": "grace@example.com",
            "password": "StrongPassword123",
            "preferred_language": "python",
            "learner_level": "intermediate",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["data"]["access_token"]
    assert reg.json()["data"]["user"]["is_guest"] is False

    # Duplicate register conflicts
    dup = client.post(
        "/api/v1/auth/register",
        json={"username": "grace_hopper", "password": "StrongPassword123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username": "grace_hopper", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login + /auth/me
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "grace_hopper", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["data"]["username"] == "grace_hopper"


def test_session_crud_and_cross_user_ownership_isolation(tmp_path):
    app = make_v1_app(tmp_path)
    client = TestClient(app)

    user_a, headers_a = auth_guest(client, "User A")
    user_b, headers_b = auth_guest(client, "User B")
    assert user_a != user_b

    created = client.post(
        "/api/v1/sessions",
        headers=headers_a,
        json={
            "topic_id": "merge_sort",
            "language": "cpp",
            "learner_level": "intermediate",
            "learning_mode": "teaching",
        },
    )
    assert created.status_code == 201
    sid = created.json()["data"]["session_id"]
    assert created.json()["data"]["topic_id"] == "merge_sort"
    assert created.json()["data"]["language"] == "cpp"

    # User B cannot read, patch, message, complete, or delete User A's session
    assert client.get(f"/api/v1/sessions/{sid}", headers=headers_b).status_code == 403
    assert client.patch(f"/api/v1/sessions/{sid}", headers=headers_b, json={"language": "java"}).status_code == 403
    assert client.post(f"/api/v1/sessions/{sid}/messages", headers=headers_b, json={"content": "hi"}).status_code == 403
    assert client.post(f"/api/v1/sessions/{sid}/complete", headers=headers_b).status_code == 403
    assert client.delete(f"/api/v1/sessions/{sid}", headers=headers_b).status_code == 403

    # User B's session list does not contain User A's session
    list_b = client.get("/api/v1/sessions", headers=headers_b).json()["data"]
    assert all(s["session_id"] != sid for s in list_b)

    # User A can update, complete, and delete their own session
    patched = client.patch(
        f"/api/v1/sessions/{sid}",
        headers=headers_a,
        json={"learning_mode": "deep_dive", "learner_level": "advanced"},
    ).json()["data"]
    assert patched["learning_mode"] == "deep_dive"
    assert patched["learner_level"] == "advanced"

    completed = client.post(f"/api/v1/sessions/{sid}/complete", headers=headers_a).json()["data"]
    assert completed["status"] == "completed"
    assert completed["completed_at"] is not None

    deleted = client.delete(f"/api/v1/sessions/{sid}", headers=headers_a)
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/sessions/{sid}", headers=headers_a).status_code == 404


def test_sessions_persist_across_app_restarts(tmp_path):
    app1 = make_v1_app(tmp_path, db_name="persist.db")
    c1 = TestClient(app1)
    _, headers = auth_guest(c1, "Persistent User")
    sid = c1.post("/api/v1/sessions", headers=headers, json={"topic_id": "binary_search"}).json()["data"]["session_id"]
    c1.post(f"/api/v1/sessions/{sid}/messages", headers=headers, json={"content": "Explain halving"})

    # New app instance pointing at the same DB
    app2 = make_v1_app(tmp_path, db_name="persist.db")
    c2 = TestClient(app2)
    sess = c2.get(f"/api/v1/sessions/{sid}", headers=headers)
    assert sess.status_code == 200
    assert sess.json()["data"]["turns_used"] == 1
    msgs = c2.get(f"/api/v1/sessions/{sid}/messages", headers=headers).json()["data"]["messages"]
    assert len(msgs) == 3  # welcome + user + tutor
