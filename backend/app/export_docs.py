"""Generate docs/openapi.yaml and live API example fixtures directly from the FastAPI app."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def main() -> None:
    root_dir = Path(__file__).resolve().parents[2]
    docs_dir = root_dir / "docs"
    examples_dir = docs_dir / "examples"
    docs_dir.mkdir(parents=True, exist_ok=True)
    examples_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "export_docs.db"
        settings = Settings(
            app_env="development",
            ai_provider="mock",
            database_url=f"sqlite:///{db_path}",
            code_execution_mode="local_restricted",
            rate_limit_enabled=False,
        )
        app = create_app(settings=settings)

        # 1. Export docs/openapi.yaml from live app.openapi()
        openapi_schema = app.openapi()
        (docs_dir / "openapi.yaml").write_text(
            yaml.safe_dump(openapi_schema, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

        # 2. Generate realistic live example payloads
        client = TestClient(app)
        guest = client.post("/api/v1/auth/guest", json={"display_name": "Ada Lovelace"}).json()
        headers = {"Authorization": f"Bearer {guest['data']['access_token']}"}

        topic_resp = client.get("/api/v1/topics/binary_search").json()
        (examples_dir / "topic_response.json").write_text(
            json.dumps(topic_resp, indent=2), encoding="utf-8"
        )

        session_resp = client.post(
            "/api/v1/sessions",
            headers=headers,
            json={
                "topic_id": "binary_search",
                "language": "python",
                "learner_level": "beginner",
                "learning_mode": "guided",
            },
        ).json()
        (examples_dir / "create_session.json").write_text(
            json.dumps(session_resp, indent=2), encoding="utf-8"
        )
        sid = session_resp["data"]["session_id"]

        tutor_msg_resp = client.post(
            f"/api/v1/sessions/{sid}/messages",
            headers=headers,
            json={
                "content": "Why do we check the middle element instead of scanning from index 0?",
                "mode": "guided",
                "request_id": "req_doc_example_1",
            },
        ).json()
        (examples_dir / "tutor_message.json").write_text(
            json.dumps(tutor_msg_resp, indent=2), encoding="utf-8"
        )

        with client.stream(
            "POST",
            f"/api/v1/sessions/{sid}/messages/stream",
            headers=headers,
            json={
                "content": "Let's trace low=0 and high=8 for target 31.",
                "mode": "guided",
                "request_id": "req_doc_stream_1",
            },
        ) as stream_res:
            stream_text = "".join(stream_res.iter_text())
        (examples_dir / "tutor_stream_events.txt").write_text(stream_text, encoding="utf-8")

        sim_resp = client.post(
            "/api/v1/simulations",
            headers=headers,
            json={
                "topic_id": "binary_search",
                "session_id": sid,
                "input_data": {
                    "array": [3, 8, 12, 17, 23, 31, 38, 42, 56],
                    "target": 31,
                },
                "start_at_step": 1,
            },
        ).json()
        (examples_dir / "simulation_trace.json").write_text(
            json.dumps(sim_resp, indent=2), encoding="utf-8"
        )

        asmt = client.post(
            f"/api/v1/sessions/{sid}/assessments",
            headers=headers,
            json={
                "topic_id": "binary_search",
                "difficulty": "beginner",
                "question_types": ["mcq", "code_tracing", "complexity_analysis"],
                "question_count": 3,
            },
        ).json()["data"]

        answers_payload = []
        for q in asmt["questions"]:
            if q["question_type"] == "mcq":
                answers_payload.append(
                    {
                        "question_id": q["question_id"],
                        "selected_option": "Because comparing arr[mid] with target no longer guarantees which half can be safely discarded",
                    }
                )
            elif q["question_type"] == "code_tracing":
                answers_payload.append(
                    {
                        "question_id": q["question_id"],
                        "answer_text": "mid sequence 4, 6, 5; found at final index 5 after 3 middle elements inspected.",
                    }
                )
            else:
                answers_payload.append(
                    {
                        "question_id": q["question_id"],
                        "answer_text": "Time complexity is O(log n) because the range halves each step; space complexity is O(1) iterative.",
                    }
                )

        asmt_result = client.post(
            f"/api/v1/assessments/{asmt['assessment_id']}/answers",
            headers=headers,
            json={"answers": answers_payload},
        ).json()
        (examples_dir / "assessment_result.json").write_text(
            json.dumps(asmt_result, indent=2), encoding="utf-8"
        )

    print("Exported docs/openapi.yaml and 6 live example fixtures successfully.")


if __name__ == "__main__":
    main()
