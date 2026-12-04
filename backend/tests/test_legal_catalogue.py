import json

from fastapi.testclient import TestClient

from backend.app.database import ROOT, connect, initialize
from backend.app.legal_catalogue import seed_legal_catalogue
from backend.app.main import create_app


def test_taxonomy_proposed_labels():
    taxonomy = json.loads((ROOT / "legal_domains.json").read_text(encoding="utf-8"))
    domains = taxonomy["domains"]
    assert taxonomy["status"] == "proposed"
    assert [row["id"] for row in domains] == list(range(14))
    keys = {row["key"] for row in domains}
    assert len(keys) == 14
    for row in domains:
        assert set(row["overlapping_domains"]) <= keys - {row["key"]}
        assert row["definition"] and row["inclusion_criteria"] and row["exclusion_criteria"]


def test_official_catalogue_search_and_unreviewed_text(tmp_path):
    database = tmp_path / "legal.sqlite3"
    initialize(database)
    seed_legal_catalogue(database)
    seed_legal_catalogue(database)
    with connect(database) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT count(*) FROM legal_instruments").fetchone() == (4,)
    with TestClient(create_app(database)) as client:
        matches = client.get("/api/legal/catalogue", params={"q": "CONSUMER", "domain_id": 3}).json()["items"]
        assert len(matches) == 1
        assert matches[0]["lifecycle"] == "unassessed"
        assert matches[0]["operation"] == "unassessed"
        assert matches[0]["sha256"] is None
        assert client.get("/api/legal/catalogue", params={"kind": "judgment", "q": "consumer"}).json() == {"items": []}
        detail = client.get("/api/legal/catalogue/consumer-protection-act-2019/official-entry").json()
        assert detail["source_status"] == "official_reference"
        assert detail["provisions"] == []
        assert client.get("/api/legal/catalogue/nonexistent/official-entry").status_code == 404
