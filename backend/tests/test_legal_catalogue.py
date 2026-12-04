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
        assert db.execute("SELECT count(*) FROM legal_instruments").fetchone() == (10,)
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

def test_reviewed_provisions_preserve_text_and_reject_changed_archive(tmp_path):
    from contextlib import closing

    import pymupdf
    import pytest

    from backend.app.knowledge import DATA, DocumentSpec, ingest_pdf, load_registry, sha256
    from backend.app.legal_catalogue import link_verified_edition
    from backend.app.legal_sections import index_reviewed_provisions

    database = tmp_path / "sections.sqlite3"
    initialize(database)
    seed_legal_catalogue(database)
    pdf = tmp_path / "test-fixture.pdf"
    with pymupdf.open() as document:
        for prefix in ("Fixture alpha", "Fixture beta"):
            page = document.new_page()
            for line in range(12):
                page.insert_text((72, 72 + line * 20), f"{prefix} line {line} of an artificial test document.")
        document.save(pdf)

    key = "consumer-protection-act-2019"
    version = "test-fixture"
    digest = sha256(pdf)
    spec = DocumentSpec(
        document_key=key, version=version, source_id="india-code", category="legislation",
        title="Artificial test fixture", publisher="Fixture", jurisdiction="Test", languages=["en"],
        official_url="https://www.indiacode.nic.in/", sha256=digest, verification="verified",
        retrieved_on="2026-12-04", verified_on="2026-12-04", verification_notes="Fixture only", raw_file="raw/legislation/test.pdf",
    )
    ingest_pdf(database, tmp_path, spec, pdf, load_registry(DATA))
    link_verified_edition(database, key, key, version)
    with closing(connect(database)) as db:
        text = [row[0] for row in db.execute("SELECT text FROM document_pages ORDER BY page_number")]
        archive = tmp_path / db.execute("SELECT raw_file FROM ingested_documents").fetchone()[0]

    manifest = tmp_path / "review.json"
    manifest.write_text(json.dumps({"sha256": digest, "verified_on": "2026-12-04", "provisions": [{
        "reference": "test-1", "first_page": 1, "last_page": 2, "start_offset": len(text[0]) - 16,
        "end_offset": 16,
    }]}), encoding="utf-8")
    assert index_reviewed_provisions(database, tmp_path, key, version, manifest) == 1
    assert index_reviewed_provisions(database, tmp_path, key, version, manifest) == 1
    with closing(connect(database)) as db:
        assert db.execute("SELECT exact_text FROM legal_provisions").fetchall() == [(text[0][-16:] + "\n" + text[1][:16],)]
    archive.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        index_reviewed_provisions(database, tmp_path, key, version, manifest)
