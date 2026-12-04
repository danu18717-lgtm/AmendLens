from contextlib import closing

from fastapi.testclient import TestClient

from backend.app.constitution_index import build_constitution_index
from backend.app.database import connect, initialize
from backend.app.knowledge import seed_knowledge
from backend.app.main import create_app


def test_review_auth_preview_decisions_projection_and_rebuild(tmp_path, monkeypatch):
    database = tmp_path / "review.sqlite3"
    initialize(database)
    seed_knowledge(database)
    build_constitution_index(database)
    key = "test-admin-authorization-only"
    headers = {"Authorization": "Bearer " + key}
    monkeypatch.delenv("AMENDLENS_REVIEW_TOKEN", raising=False)
    with TestClient(create_app(database)) as client:
        assert client.get("/review").status_code == 200
        assert client.get("/api/review/summary", headers=headers).status_code == 503
        monkeypatch.setenv("AMENDLENS_REVIEW_TOKEN", key)
        assert client.get("/api/review/summary").status_code == 401
        summary = client.get("/api/review/summary", headers=headers).json()
        assert summary["manually_verified_links"] >= 57
        assert summary["automatically_validated_links"] == 0
        notes = client.get("/api/review/notes", params={"page": 42}, headers=headers).json()
        item = next(row for row in notes if row["marker"] == "2")
        route = "/api/review/notes/" + str(item["id"])
        note = client.get(route, headers=headers).json()
        assert note["confidence"] == "manually_verified"
        assert note["markers"]
        assert client.get(route + "/page.png", headers=headers).content.startswith(b"\x89PNG")
        data = {"action": "approve", "target": "21", "amendment": 86,
                "justification": "Testing a deliberately invalid candidate",
                "note_hash": note["note_hash"], "last_decision": None}
        assert client.post(route + "/decision", headers=headers, json=data).status_code == 422
        data.update(action="unresolved", justification="Testing audit and removal from the citizen API")
        assert client.post(route + "/decision", headers=headers, json=data).status_code == 200
        assert client.post(route + "/decision", headers=headers, json=data).status_code == 409
        assert client.get("/api/constitution/articles/21A/amendments").json()["items"] == []
        with closing(connect(database)) as db, db:
            db.execute("UPDATE constitution_index SET revision='force-rebuild'")
        build_constitution_index(database)
        note = client.get(route, headers=headers).json()
        assert note["confidence"] == "unresolved"
        assert note["audit"][0]["action"] == "unresolved"
        data.update(action="correct", target="21A", last_decision=note["last_decision"],
                    justification="Visually linked the marker to the heading on this page")
        assert client.post(route + "/decision", headers=headers, json=data).status_code == 200
        assert client.get("/api/constitution/articles/21A/amendments").json()["items"][0]["amendment_number"] == 86
        note = client.get(route, headers=headers).json()
        data.update(action="reject", last_decision=note["last_decision"],
                    justification="Rejected in disposable test data after restoring the link")
        assert client.post(route + "/decision", headers=headers, json=data).status_code == 200
        note = client.get(route, headers=headers).json()
        assert [entry["action"] for entry in note["audit"]] == ["reject", "correct", "unresolved"]
