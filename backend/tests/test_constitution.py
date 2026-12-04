from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend.app.constitution_extract import Note, amendment_number, amendment_references, join_reviewed_continuation
from backend.app.constitution_index import build_constitution_index
from backend.app.database import connect, initialize
from backend.app.knowledge import seed_knowledge
from backend.app.main import create_app


@pytest.fixture(scope="module")
def indexed(tmp_path_factory):
    database = tmp_path_factory.mktemp("constitution") / "index.sqlite3"
    initialize(database)
    seed_knowledge(database)
    stats = build_constitution_index(database)
    assert build_constitution_index(database) == stats
    with TestClient(create_app(database)) as client:
        yield client, database


@pytest.mark.parametrize(("number", "page", "amendment", "target"), [
    ("21A", 42, 86, "21A"),
    ("300A", 201, 44, "Part XII / Chapter IV"),
    ("330A", 221, 106, "330A"),
    ("332A", 223, 106, "332A"),
    ("334A", 224, 106, "334A"),
    ("243D", 152, 73, "Part IX"),
    ("243T", 160, 74, "Part IXA"),
    ("19", 40, 97, "19(1)(c)"),
    ("368", 259, 24, "368(1)"),
])
def test_reviewed_samples_and_citation_chain(indexed, number, page, amendment, target):
    client, _ = indexed
    article = client.get(f"/api/constitution/articles/{number}").json()
    assert article["first_page"] == page
    assert article["verification"] == "sample_reviewed"
    change = next(item for item in article["history"]
                  if item["amendment_number"] == amendment and item["target"] == target)
    response = client.get(f"/api/constitution/evidence/{change['evidence_id']}")
    evidence = response.json()
    assert evidence["status"] == "reviewed"
    assert change["status"] == "verified"
    assert evidence["original_text"] == change["original_text"]
    assert evidence["printed_page"]
    assert evidence["pdf_url"] == f"{article['source']['official_url']}#page={evidence['page']}"
    assert change["scope"] == ("containing_structure" if target.startswith("Part ") else "article")
    if amendment == 106:
        assert change["effective_date"] == "2026-04-16"
        assert "notified" not in evidence["original_text"]


def test_exact_text_and_omission(indexed):
    client, _ = indexed
    first = client.get("/api/constitution/articles/21").json()
    assert not first["history"]
    assert "No person shall be" in first["original_text"]
    education = client.get("/api/constitution/articles/21A").json()
    assert "free and" in education["original_text"]
    assert education["display_text"].startswith("²[21A.")
    omitted = client.get("/api/constitution/articles/31").json()
    assert omitted["omitted"] == 1
    assert "Omitted by" in omitted["original_text"]
    assert "Saving of Certain Laws" not in omitted["original_text"]
    assert not omitted["history"]


def test_spanning_clauses_dates_and_repeated_markers(indexed):
    client, _ = indexed
    article = client.get("/api/constitution/articles/19").json()
    assert (article["first_page"], article["last_page"]) == (40, 42)
    assert "the interests of the general public" in article["original_text"]
    assert any(clause["reference"] == "19(1)(c)" for clause in article["clauses"])
    notes = client.get("/api/constitution/articles/19/footnotes").json()["items"]
    same_marker = {(note["page"], note["amendment_number"]) for note in notes if note["marker"] == "1"}
    assert {(41, 44), (42, 1)} <= same_marker
    history = client.get("/api/constitution/articles/19/amendments").json()["items"]
    assert next(x for x in history if x["page"] == 41 and x["marker"] == "3")["effective_date"] is None
    assert any(x["target"] == "19(1)(f)" and x["operation"] == "omission" for x in history)
    assert client.get("/api/constitution/articles/243T").json()["last_page"] == 161


def test_retrieval_filters_relationships_and_audit(indexed):
    client, database = indexed
    assert client.get("/api/constitution/articles", params={"q": "Article 21A"}).json()["items"][0]["reference"] == "21A"
    assert any(x["reference"] == "21A" for x in client.get("/api/constitution/articles", params={"q": "right to education"}).json()["items"])
    items = client.get("/api/constitution/amendments", params={"number": 106, "year": 2023, "operation": "insertion"}).json()["items"]
    assert [entry["number"] for entry in items] == [106]
    assert {x["reference"] for x in client.get("/api/constitution/amendments/106/articles").json()["items"]} == {"239AA", "330A", "332A", "334A"}
    assert any(x["reference"] == "243D" and x["scope"] == "containing_structure"
               for x in client.get("/api/constitution/amendments/73/articles").json()["items"])
    structure = client.get("/api/constitution/structure").json()["items"]
    assert sum(row["kind"] == "schedule" for row in structure) == 12
    assert client.get("/api/constitution/structure/Part%20IX").status_code == 200
    assert client.get("/api/constitution/articles/999").status_code == 404
    assert client.get("/api/constitution/amendments/999").status_code == 404
    stats = client.get("/api/constitution/statistics").json()
    assert stats["unresolved_footnotes"] > 0 and stats["persisted_duplicate_provision_keys"] == 0
    with closing(connect(database)) as db:
        pending = db.execute("SELECT id FROM constitution_notes WHERE status='unresolved' LIMIT 1").fetchone()[0]
        assert db.execute("SELECT 1 FROM constitution_changes WHERE note_id=? AND status='verified'", (pending,)).fetchone() is None
    assert client.get(f"/api/constitution/evidence/{pending}").json()["status"] == "unresolved"
    assert client.get("/api/knowledge").json()["analysis_available"] is False


def test_missing_or_uncertain_amendment_metadata_is_never_inferred():
    assert amendment_number("One-hundred and Sixth Amendment") == 106
    assert amendment_number("Nonspecific Amendment") is None
    assert amendment_references("1. Subs. by s. 3, ibid.") == []
    found = amendment_references("2. Subs. by the Constitution (First Amendment) Act, 1951, s. 3 (with retrospective effect).")
    assert found[0]["operation"] == "substitution"
    assert found[0]["effective"] is None


def test_reviewed_footnote_can_span_pages_without_inferred_association():
    anchor = Note(10, 10, "2", 1, "1", ["1. First line"], {"21A"})
    fragment = Note(11, 11, "3", 1, None, ["continued on following page"])
    notes = [anchor, fragment]
    with pytest.raises(ValueError):
        join_reviewed_continuation(notes, 9, "1")
    assert len(notes) == 2
    join_reviewed_continuation(notes, 10, "1")
    assert notes == [anchor]
    assert (anchor.page, anchor.last_page, anchor.candidates) == (10, 11, {"21A"})
    assert anchor.lines[-1] == "continued on following page"
