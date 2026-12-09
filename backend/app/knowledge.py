import hashlib
import json
import os
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urljoin, urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from .database import DATA, connect

MAX_PDF_BYTES = 50 * 1024 * 1024

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Category = Literal["constitution", "amendments", "legislation", "judgments", "legal_aid"]


class DocumentSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_key: Identifier
    source_id: Identifier
    category: Category
    title: str
    publisher: str
    official_url: str
    version: str
    edition_as_of: date | None = None
    publication_date: date | None = None
    publication_year: int | None = None
    effective_date: date | None = None
    languages: list[str]
    jurisdiction: str
    amendments_through: int | None = None
    retrieved_on: date
    verified_on: date | None = None
    verification: Literal["pending", "verified"] = "pending"
    verification_notes: str | None = None
    sha256: Digest | None = None
    raw_file: str | None = None
    supersedes_version: str | None = None

    @model_validator(mode="after")
    def require_verification_evidence(self):
        if self.verification == "verified":
            if not self.sha256 or not self.verified_on or not (self.verification_notes or "").strip():
                raise ValueError("Verified editions need a pinned hash, review date and provenance")
            if self.verified_on < self.retrieved_on:
                raise ValueError("Verification cannot precede retrieval")
        return self


def read_specs(path: Path) -> list[DocumentSpec]:
    records = json.loads(path.read_text(encoding="utf-8"))
    return [DocumentSpec.model_validate(record) for record in records]


def load_registry(root: Path = DATA) -> dict[str, dict]:
    return {entry["id"]: entry for entry in json.loads((root / "metadata" / "sources.json").read_text(encoding="utf-8"))}


def register_sources(database: Path, registry: dict[str, dict]) -> None:
    with closing(connect(database)) as db, db:
        db.executemany(
            """INSERT INTO official_sources (id, name, url, verification, checked_on)
            VALUES (:id, :name, :url, :verification, :checked_on)
            ON CONFLICT(id) DO UPDATE SET name=excluded.name, url=excluded.url,
                verification=excluded.verification, checked_on=excluded.checked_on
            """,
            registry.values(),
        )


def checked_url(url: str, hosts: list[str]) -> str:
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.hostname not in hosts or parts.port not in (None, 443)
            or parts.username is not None or parts.password is not None):
        raise ValueError("PDF URL and every redirect must use a registered HTTPS host")
    return url


@contextmanager
def download_pdf(url: str, hosts: list[str], client: httpx.Client):
    with tempfile.TemporaryDirectory(prefix="amendlens-pdf-") as directory:
        target = Path(directory) / "download.pdf"
        for _ in range(5):
            with client.stream("GET", checked_url(url, hosts), follow_redirects=False) as response:
                if response.is_redirect:
                    url = urljoin(url, response.headers["location"])
                    continue
                response.raise_for_status()
                with target.open("wb") as out:
                    for chunk in response.iter_bytes(65536):
                        if out.tell() + len(chunk) > MAX_PDF_BYTES:
                            raise ValueError("Downloaded PDF exceeds 50 MiB")
                        out.write(chunk)
                break
        else:
            raise ValueError("Too many PDF redirects")
        yield target


def raw_path(root: Path, spec: DocumentSpec, digest: str) -> Path:
    directory = (root / "raw" / spec.category).resolve()
    default = directory / f"{spec.document_key}-{digest}.pdf"
    target = (root / spec.raw_file).resolve() if spec.raw_file else default
    if target.parent != directory or target.suffix.lower() != ".pdf":
        raise ValueError("Raw PDF path must stay in its dataset category")
    return target


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive(source: Path, target: Path, digest: str) -> None:
    if target.exists():
        if sha256(target) != digest:
            raise ValueError("Raw file exists with different bytes")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".partial", delete=False) as temporary:
        staging = Path(temporary.name)
        try:
            data = source.read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Input changed during ingestion")
            temporary.write(data)
            temporary.close()
            # Publish atomically without replacing existing bytes. Windows rename refuses overwrites.
            try:
                if os.name == "nt":
                    os.rename(staging, target)
                else:
                    os.link(staging, target)
            except FileExistsError:
                if sha256(target) != digest:
                    raise ValueError("Concurrent raw import has different bytes") from None
        finally:
            temporary.close()
            staging.unlink(missing_ok=True)


def ingest_pdf(database: Path, root: Path, spec: DocumentSpec, source: Path, registry: dict[str, dict]) -> str:
    import pymupdf
    from .pdf_ingestion import extract_pages, require_intact, validate_pdf

    owner = registry.get(spec.source_id)
    if not owner or owner["verification"] != "verified":
        raise ValueError("Document needs a verified registry source")
    checked_url(spec.official_url, owner["hosts"])
    validate_pdf(source)
    digest = sha256(source)
    if spec.sha256 and digest != spec.sha256:
        raise ValueError("PDF checksum differs from reviewed metadata")
    target = raw_path(root, spec, digest)
    relative_path = target.relative_to(root.resolve()).as_posix()
    register_sources(database, registry)
    with closing(connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            """SELECT v.sha256, d.raw_file FROM source_versions v
                LEFT JOIN ingested_documents d ON d.source_version_id=v.id
                WHERE v.document_key=? AND v.version=?""",
            (spec.document_key, spec.version),
        ).fetchone()
        if existing:
            if existing[0] != digest:
                raise ValueError("This edition already has different bytes; use a new version")
            if existing[1] != relative_path:
                raise ValueError("This edition already has a different registered raw path")
            archive(source, target, digest)
            return "duplicate"
        duplicate = db.execute("SELECT 1 FROM ingested_documents WHERE sha256=?", (digest,)).fetchone()
        if duplicate:
            raise ValueError("PDF bytes already belong to another edition")
        supersedes = None
        if spec.supersedes_version:
            row = db.execute(
                "SELECT id FROM source_versions WHERE document_key=? AND version=?",
                (spec.document_key, spec.supersedes_version),
            ).fetchone()
            if not row:
                raise ValueError("Superseded edition must already be ingested")
            supersedes = row[0]

        with pymupdf.open(source, filetype="pdf") as document:
            require_intact(document)
            meta = spec.model_dump(mode="json")
            version_id = db.execute(
                """INSERT INTO source_versions (document_key, title, publisher, official_url, version,
                   publication_date, effective_date, retrieved_at, sha256, jurisdiction, verification, supersedes_id)
                   VALUES (:document_key, :title, :publisher, :official_url, :version,
                   :publication_date, :effective_date, :retrieved_on, :digest, :jurisdiction, :verification, :supersedes)
                """,
                dict(meta, digest=digest, supersedes=supersedes),
            ).lastrowid
            db.execute(
                """INSERT INTO ingested_documents (source_version_id, source_id, category, sha256, raw_file,
                   edition_as_of, publication_year, languages_json, amendments_through, verified_on,
                   verification_notes, page_count, review_page_count, pdf_metadata_json, extractor_version)
                   VALUES (:version_id, :source_id, :category, :digest, :archive, :edition_as_of, :publication_year,
                   :languages_json, :amendments_through, :verified_on, :verification_notes, :pages, 0,
                   :pdf_metadata, :extractor_version)
                """,
                dict(meta, version_id=version_id, digest=digest, archive=relative_path,
                     languages_json=json.dumps(spec.languages), pages=document.page_count,
                     pdf_metadata=json.dumps(document.metadata, ensure_ascii=False), extractor_version=pymupdf.pymupdf_version),
            )
            review_count = 0
            for page in extract_pages(document, "kn" in spec.languages):
                review_count += bool(page.review_flags)
                db.execute(
                    "INSERT INTO document_pages VALUES (?, ?, ?, ?, ?, ?)",
                    (version_id, page.number, page.label, page.text, json.dumps(page.spans, ensure_ascii=False),
                     json.dumps(page.review_flags)),
                )
            db.execute("UPDATE ingested_documents SET review_page_count=? WHERE source_version_id=?",
                       (review_count, version_id))
            archive(source, target, digest)
    return "ingested"


def seed_knowledge(database: Path, root: Path = DATA) -> dict[str, str]:
    registry = load_registry(root)
    register_sources(database, registry)
    result = {}
    for spec in read_specs(root / "metadata" / "constitution.json"):
        path = raw_path(root, spec, spec.sha256 or "")
        result[spec.document_key] = ingest_pdf(database, root, spec, path, registry) if path.is_file() else "missing"
    return result


def knowledge_catalog(database: Path) -> dict:
    with closing(connect(database)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        sources = [dict(row) for row in db.execute(
            "SELECT id, name, url, checked_on FROM official_sources WHERE verification='verified' ORDER BY name"
        )]
        documents = [dict(row) for row in db.execute(
            """SELECT d.source_version_id AS id, v.document_key, d.source_id, v.title, v.publisher, v.official_url,
                v.version, d.edition_as_of, v.publication_date, d.publication_year, v.retrieved_at,
                v.sha256, d.languages_json, d.amendments_through, d.verified_on, d.page_count, d.review_page_count
                FROM ingested_documents d JOIN source_versions v ON v.id=d.source_version_id
                JOIN official_sources s ON s.id=d.source_id
                WHERE v.verification='verified' AND s.verification='verified'
                ORDER BY d.edition_as_of DESC, v.document_key
            """
        )]
    for document in documents:
        document["languages"] = json.loads(document.pop("languages_json"))
    dates = [document["verified_on"] for document in documents if document["verified_on"]]
    return {
        "status": "official_documents_available" if documents else "not_configured",
        "analysis_available": False,
        "last_verified_update": max(dates, default=None),
        "sources": sources,
        "documents": documents,
    }


def quality_report(database: Path) -> list[dict]:
    from .pdf_ingestion import has_superscript_candidate

    with closing(connect(database)) as db:
        report = []
        for version_id, key, version, total, extractor in db.execute(
            """SELECT d.source_version_id, v.document_key, v.version, d.page_count, d.extractor_version
                FROM ingested_documents d JOIN source_versions v ON v.id=d.source_version_id
                ORDER BY v.document_key, v.version"""
        ):
            counts: Counter[str] = Counter()
            flagged_pages = {}
            marker_pages = 0
            text_pages = 0
            for number, text, spans, flags in db.execute(
                """SELECT page_number, text, spans_json, review_flags_json FROM document_pages
                   WHERE source_version_id=? ORDER BY page_number""", (version_id,),
            ):
                review = json.loads(flags)
                text_pages += bool(text.strip())
                marker_pages += any(map(has_superscript_candidate, json.loads(spans)))
                if review:
                    counts.update(review)
                    flagged_pages[str(number)] = review
            report.append({
                "document_key": key, "version": version, "page_count": total, "pages_with_text": text_pages,
                "pages_with_superscript_candidates": marker_pages, "extractor_version": extractor,
                "flag_counts": dict(sorted(counts.items())), "flagged_pages": flagged_pages,
            })
    return report
