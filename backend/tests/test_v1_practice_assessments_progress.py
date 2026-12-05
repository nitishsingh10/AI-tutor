"""Tests for practice submissions, hidden test privacy, assessments, progress, mastery, and E2E journey."""

from fastapi.testclient import TestClient

from tests.v1_helpers import auth_guest, make_v1_app


def test_practice_problem_hides_hidden_cases_and_evaluates_statuses(tmp_path):
    app = make_v1_app(tmp_path, code_execution_mode="local_restricted")
    client = TestClient(app)
    _, headers = auth_guest(client)

    prob = client.get("/api/v1/problems/binary_search_find_target").json()["data"]
    assert prob["public_test_count"] == 2
    assert prob["hidden_test_count"] == 6
    assert len(prob["examples"]) == 2
    assert "[-10, -3, 0, 5, 9, 12]" not in str(prob)  # Hidden test case values never leaked
    assert "[2, 5, 9, 14, 18, 21, 27]" not in str(prob)

    # 1. Accepted Python submission
    good_code = (
        "def binary_search(arr, target):\n"
        "    l, r = 0, len(arr) - 1\n"
        "    while l <= r:\n"
        "        m = (l + r) // 2\n"
        "        if arr[m] == target: return m\n"
        "        if arr[m] < target: l = m + 1\n"
        "        else: r = m - 1\n"
        "    return -1\n"
    )
    sub_ok = client.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=headers,
        json={"language": "python", "code": good_code},
    )
    assert sub_ok.status_code == 201
    sdata = sub_ok.json()["data"]
    assert sdata["status"] == "accepted"
    assert sdata["passed_count"] == 8
    assert sdata["hidden_passed_count"] == 6
    assert len(sdata["public_results"]) == 2  # Only public cases returned

    # 2. Wrong answer
    sub_wa = client.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=headers,
        json={"language": "python", "code": "def binary_search(arr, target): return 0"},
    ).json()["data"]
    assert sub_wa["status"] == "wrong_answer"

    # 3. Hint and Explain endpoints
    hint = client.post(f"/api/v1/submissions/{sub_wa['submission_id']}/hint", headers=headers).json()["data"]
    assert hint["hint"]
    expl = client.post(f"/api/v1/submissions/{sub_wa['submission_id']}/explain", headers=headers).json()["data"]
    assert expl["explanation"]

    # 4. Time limit exceeded
    sub_tle = client.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=headers,
        json={"language": "python", "code": "def binary_search(arr, target):\n    while True: pass"},
    ).json()["data"]
    assert sub_tle["status"] == "time_limit_exceeded"

    # 5. Compilation error in C++
    sub_ce = client.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=headers,
        json={"language": "cpp", "code": "int binary_search(const vector<int>& arr, int target) { broken syntax }"},
    ).json()["data"]
    assert sub_ce["status"] == "compilation_error"


def test_code_execution_unavailable_when_disabled_and_security_blocks(tmp_path):
    app_disabled = make_v1_app(tmp_path, code_execution_mode="disabled", db_name="disabled.db")
    c_dis = TestClient(app_disabled)
    _, h_dis = auth_guest(c_dis)

    langs = c_dis.get("/api/v1/code/languages").json()["data"]
    assert langs["execution_available"] is False
    assert c_dis.post("/api/v1/code/run", headers=h_dis, json={"language": "python", "code": "print(1)"}).status_code == 503

    sub_unavail = c_dis.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=h_dis,
        json={"language": "python", "code": "def binary_search(arr, target): return -1"},
    ).json()["data"]
    assert sub_unavail["status"] == "evaluation_unavailable"

    # Security blocks in local_restricted mode
    app_local = make_v1_app(tmp_path, code_execution_mode="local_restricted", db_name="local.db")
    c_loc = TestClient(app_local)
    _, h_loc = auth_guest(c_loc)

    blocked_py = c_loc.post(
        "/api/v1/code/run",
        headers=h_loc,
        json={"language": "python", "code": "import os\nprint(os.environ)"},
    ).json()["data"]
    assert blocked_py["status"] == "blocked"
    assert blocked_py["accepted"] is False

    blocked_java = c_loc.post(
        "/api/v1/code/run",
        headers=h_loc,
        json={"language": "java", "code": r"public class Main { public static void main(String[] a){ \u0072untime(); } }"},
    ).json()["data"]
    assert blocked_java["status"] == "blocked"


def test_full_learner_journey_and_strict_mastery_progression(tmp_path):
    app = make_v1_app(tmp_path, ai_provider="mock", code_execution_mode="local_restricted")
    client = TestClient(app)

    # 1. Guest auth + initial recommendation highlights Binary Search
    _, headers = auth_guest(client, "E2E Learner")
    recs0 = client.get("/api/v1/users/me/recommendations", headers=headers).json()["data"]
    assert recs0[0]["topic_id"] == "binary_search"
    assert recs0[0]["action_type"] == "start_featured"

    # 2. Create session & complete lesson -> MUST NOT mark topic mastered yet!
    sid = client.post("/api/v1/sessions", headers=headers, json={"topic_id": "binary_search"}).json()["data"]["session_id"]
    client.post(f"/api/v1/sessions/{sid}/lessons/binary_search_core/start", headers=headers)
    lp = client.post(f"/api/v1/sessions/{sid}/lessons/binary_search_core/complete", headers=headers).json()["data"]
    assert lp["topic_progress_status"] == "in_progress"

    mastery_early = client.get("/api/v1/users/me/mastery", headers=headers).json()["data"]
    assert mastery_early["mastered_count"] == 0

    # 3. Run simulation
    sim = client.post("/api/v1/simulations", headers=headers, json={"topic_id": "binary_search", "session_id": sid}).json()["data"]
    client.post(f"/api/v1/simulations/{sim['simulation_id']}/step", headers=headers, json={"direction": "forward"})

    # 4. Complete assessment with high accuracy
    asmt = client.post(
        f"/api/v1/sessions/{sid}/assessments",
        headers=headers,
        json={"topic_id": "binary_search", "question_types": ["mcq", "code_tracing", "complexity_analysis"], "question_count": 3},
    ).json()["data"]
    ans = []
    for q in asmt["questions"]:
        if q["question_type"] == "mcq":
            ans.append({"question_id": q["question_id"], "selected_option": q["options"][1]})
        elif q["question_type"] == "code_tracing":
            ans.append({"question_id": q["question_id"], "answer_text": "mid 4, 6, 5; final index 5; 3 inspected"})
        else:
            ans.append({"question_id": q["question_id"], "answer_text": "Time O(log n) halving and O(1) iterative space"})
    res = client.post(f"/api/v1/assessments/{asmt['assessment_id']}/answers", headers=headers, json={"answers": ans}).json()["data"]
    assert res["overall_score"] == 1.0
    assert res["understanding_level"] == "Demonstrated Understanding"

    # Still proficient (needs practice problem solved too for mastery!)
    mastery_mid = client.get("/api/v1/users/me/mastery", headers=headers).json()["data"]
    assert mastery_mid["proficient_count"] == 1
    assert mastery_mid["mastered_count"] == 0

    # 5. Solve practice problem -> Now mastered!
    sub_pass = client.post(
        "/api/v1/problems/binary_search_find_target/submissions",
        headers=headers,
        json={
            "language": "python",
            "session_id": sid,
            "code": (
                "def binary_search(arr, target):\n"
                "    l, r = 0, len(arr) - 1\n"
                "    while l <= r:\n"
                "        m = (l + r) // 2\n"
                "        if arr[m] == target: return m\n"
                "        if arr[m] < target: l = m + 1\n"
                "        else: r = m - 1\n"
                "    return -1\n"
            ),
        },
    ).json()["data"]
    assert sub_pass["status"] == "accepted"

    progress = client.get("/api/v1/users/me/progress", headers=headers).json()["data"]
    assert progress["topics_mastered"] == 1
    assert progress["total_problems_solved"] == 1
    assert progress["total_assessments_completed"] == 1

    history = client.get("/api/v1/users/me/history", headers=headers).json()["data"]
    assert len(history) >= 5
