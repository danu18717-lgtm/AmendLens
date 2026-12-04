import json
from contextlib import closing
from datetime import date

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend.app.database import DATA, SCHEMA, connect, initialize
from backend.app.knowledge import (
    DocumentSpec, download_pdf, ingest_pdf, load_registry, quality_report, seed_knowledge, sha256,
)
from backend.app.main import create_app


@pytest.fixture
def dataset(tmp_path):
    path = tmp_path / "test.sqlite3"
    initialize(path)
    return path, tmp_path / "dataset", load_registry()


@pytest.fixture
def sample(tmp_path):
    path = tmp_path / "test.pdf"
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((70, 85), "Constitution fixture", fontsize=14)
        page.insert_text((193, 80), "1", fontsize=8)
        page.insert_text((70, 740), "1. Inserted by the fixture amendment.", fontsize=10)
        image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 10, 10), False)
        image.clear_with(225)
        page = pdf.new_page()
        page.insert_image(page.rect, pixmap=image, keep_proportion=False)
        pdf.save(path)
    return path


def specification(path, **overrides):
    data = dict(
        document_key="fixture", source_id="legislative-department", category="constitution",
        title="Constitution fixture", publisher="Fixture publisher",
        official_url="https://www.legislative.gov.in/fixture.pdf", version="Test edition",
        edition_as_of=date(2026, 9, 10), publication_year=2026, languages=["en"], jurisdiction="India",
        retrieved_on=date(2026, 12, 4), verified_on=date(2026, 12, 4),
        verification="verified", verification_notes="Synthetic test fixture", sha256=sha256(path),
    )
    return DocumentSpec(**(data | overrides))


def test_ingestion_preserves_original_and_page_spans(dataset, sample):
    database, root, registry = dataset
    spec = specification(sample)
    assert ingest_pdf(database, root, spec, sample, registry) == "ingested"
    [raw] = list(root.glob("raw/constitution/*.pdf"))
    assert raw.read_bytes() == sample.read_bytes()

    with closing(connect(database)) as db:
        assert db.execute("SELECT official_url, sha256 FROM source_versions").fetchone() == (spec.official_url, spec.sha256)
        rows = db.execute("SELECT page_number, text, spans_json, review_flags_json FROM document_pages ORDER BY page_number").fetchall()
    assert [row[0] for row in rows] == [1, 2]
    assert "1. Inserted" in rows[0][1]
    assert any(span["text"].strip() == "1" and span["bbox"] for span in json.loads(rows[0][2]))
    assert json.loads(rows[1][3]) == ["image_only_or_sparse"]
    report = quality_report(database)[0]
    assert report["flagged_pages"] == {"2": ["image_only_or_sparse"]}


def test_duplicate_and_edition_conflict(dataset, sample, tmp_path):
    database, root, registry = dataset
    spec = specification(sample)
    ingest_pdf(database, root, spec, sample, registry)
    assert ingest_pdf(database, root, spec, sample, registry) == "duplicate"
    with pytest.raises(ValueError, match="different registered raw path"):
        ingest_pdf(database, root, specification(sample, raw_file="raw/constitution/alias.pdf"), sample, registry)
    with pytest.raises(ValueError, match="another edition"):
        ingest_pdf(database, root, specification(sample, document_key="other"), sample, registry)
    changed = tmp_path / "changed.pdf"
    with pymupdf.open(sample) as pdf:
        pdf.new_page()
        pdf.save(changed)
    with pytest.raises(ValueError, match="already has different bytes"):
        ingest_pdf(database, root, specification(changed), changed, registry)
    assert ingest_pdf(database, root, specification(changed, version="Second", supersedes_version=spec.version),
                      changed, registry) == "ingested"
    with closing(connect(database)) as db:
        assert db.execute("SELECT supersedes_id FROM source_versions WHERE version='Second'").fetchone() == (1,)


@pytest.mark.parametrize("kind", ["html", "corrupt", "hash", "unofficial"])
def test_invalid_inputs_do_not_create_public_documents(dataset, sample, tmp_path, kind):
    database, root, registry = dataset
    spec = specification(sample)
    path = sample
    if kind in {"html", "corrupt"}:
        path = tmp_path / "invalid.pdf"
        path.write_bytes(b"<html>failure</html>" if kind == "html" else b"%PDF-1.7\ninvalid\n%%EOF")
        spec = specification(path)
    elif kind == "hash":
        spec = specification(sample, sha256="0" * 64)
    else:
        spec = specification(sample, official_url="https://www.legislative.gov.in.example.org/fixture.pdf")
    with pytest.raises((ValueError, pymupdf.FileDataError)):
        ingest_pdf(database, root, spec, path, registry)
    with closing(connect(database)) as db:
        assert db.execute("SELECT COUNT(*) FROM source_versions").fetchone() == (0,)
    assert list(root.glob("raw/**/*.pdf")) == []


def test_page_failure_is_visible(dataset, sample, monkeypatch):
    read_text = pymupdf.Page.get_text

    def fail_second_page(page, *args, **kwargs):
        if page.number == 1:
            raise RuntimeError("fixture extraction failure")
        return read_text(page, *args, **kwargs)

    monkeypatch.setattr(pymupdf.Page, "get_text", fail_second_page)
    database, root, registry = dataset
    ingest_pdf(database, root, specification(sample), sample, registry)
    assert quality_report(database)[0]["flagged_pages"] == {"2": ["page_extraction_failed"]}


def test_download_validates_redirect_before_following(sample):
    hosts = ["www.legislative.gov.in"]

    def handle(request):
        assert request.url.host == hosts[0]
        if request.url.path == "/unsafe":
            return httpx.Response(302, headers={"Location": "https://example.com/file.pdf"})
        if request.url.path == "/safe":
            return httpx.Response(302, headers={"Location": "/file.pdf"})
        return httpx.Response(200, content=sample.read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises(ValueError, match="registered HTTPS"):
            with download_pdf("https://www.legislative.gov.in/unsafe", hosts, client):
                pytest.fail("Off-registry redirect was accepted")
        with download_pdf("https://www.legislative.gov.in/safe", hosts, client) as path:
            assert path.read_bytes() == sample.read_bytes()
        assert not path.exists()


def test_catalog_excludes_pending_and_reports_real_metadata(dataset, sample, tmp_path):
    database, root, registry = dataset
    verified = specification(sample)
    ingest_pdf(database, root, verified, sample, registry)
    altered = tmp_path / "pending.pdf"
    with pymupdf.open(sample) as pdf:
        pdf.new_page()
        pdf.save(altered)
    ingest_pdf(database, root, specification(altered, document_key="pending", verification="pending",
                                             verified_on=None), altered, registry)
    with TestClient(create_app(database)) as client:
        result = client.get("/api/knowledge").json()
        assert result["status"] == "official_documents_available"
        assert result["analysis_available"] is False
        assert result["last_verified_update"] == "2026-12-04"
        assert len(result["sources"]) == 5
        [public] = result["documents"]
        assert public["official_url"] == verified.official_url
        assert public["publication_date"] is None
        assert public["edition_as_of"] == "2026-09-10"
        assert public["version"] == verified.version
        assert public["review_page_count"] == 1
        assert client.get("/api/health").json()["knowledge_status"] == result["status"]
        assert client.post("/api/scenarios", json={"text": "Example", "language": "en"}).json()["evidence"] == []


def test_migration_preserves_phase_one_records(tmp_path):
    database = tmp_path / "old.sqlite3"
    with closing(connect(database)) as db, db:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.execute("INSERT INTO amendments (number, act_name, year) VALUES (1, 'Test', 1951)")
    initialize(database)
    with closing(connect(database)) as db:
        assert db.execute("SELECT MAX(version) FROM schema_metadata").fetchone() == (2,)
        assert db.execute("SELECT act_name FROM amendments").fetchone() == ("Test",)


def test_official_editions_preserve_sample_footnotes(tmp_path):
    database = tmp_path / "official.sqlite3"
    initialize(database)
    assert set(seed_knowledge(database, DATA).values()) == {"ingested"}
    assert set(seed_knowledge(database, DATA).values()) == {"duplicate"}
    with closing(connect(database)) as db:
        rows = dict(db.execute("""SELECT v.document_key, COUNT(*) FROM document_pages p
            JOIN source_versions v ON v.id=p.source_version_id GROUP BY v.document_key"""))
        assert rows == {"constitution-en": 402, "constitution-en-kn": 799}
        for key, number in [("constitution-en", 42), ("constitution-en-kn", 79)]:
            text, spans = db.execute("""SELECT p.text, p.spans_json FROM document_pages p JOIN source_versions v
                ON v.id=p.source_version_id WHERE v.document_key=? AND p.page_number=?""", (key, number)).fetchone()
            assert "21A." in text and "Eighty-sixth Amendment" in text
            assert any(span["text"].strip() == "2" for span in json.loads(spans))
        assert db.execute("SELECT COUNT(*) FROM amendment_mappings").fetchone() == (0,)
