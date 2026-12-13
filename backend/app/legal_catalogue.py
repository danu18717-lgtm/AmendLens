import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Query

from .database import DATA, ROOT, connect
from .knowledge import register_sources

CATALOGUE = DATA / "metadata" / "legal-catalog.json"


def seed_legal_catalogue(path: Path) -> None:
    registry = {item["id"]: item for item in json.loads((DATA / "metadata" / "sources.json").read_text(encoding="utf-8"))}
    domains = json.loads((ROOT / "legal_domains.json").read_text(encoding="utf-8"))["domains"]
    domain_ids = {domain["id"] for domain in domains}
    references = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    for item in references:
        url = urlsplit(item["official_url"])
        source = registry[item["source_id"]]
        if (url.scheme != "https" or url.netloc not in source["hosts"]
                or source["verification"] != "verified" or item["domain_id"] not in domain_ids):
            raise ValueError(f"Invalid legal catalogue reference {item['id']}")
    register_sources(path, registry)
    with closing(connect(path)) as db, db:
        for item in references:
            db.execute(
                """INSERT INTO legal_instruments
                   VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                       lifecycle=excluded.lifecycle, operation=excluded.operation
                   WHERE excluded.lifecycle IN ('superseded', 'repealed')""",
                (item["id"], item["kind"], item["title"], item["domain_id"],
                 item["jurisdiction"], item.get("enacted_on"),
                 item.get("lifecycle", "unassessed"), item.get("operation", "unassessed")),
            )
            db.execute(
                """INSERT OR IGNORE INTO legal_source_editions
                   VALUES (?, 'official-entry', ?, ?, NULL, ?, 'official_reference', NULL, NULL)""",
                (item["id"], item["source_id"], item["official_url"], item["verified_on"]),
            )


def legal_router(path: Path) -> APIRouter:
    router = APIRouter(prefix="/api/legal")
    select = """
        SELECT i.*, e.edition, e.official_url, e.verified_on, e.retrieved_on, e.sha256,
               e.source_status, s.name AS source_name
        FROM legal_instruments i JOIN legal_source_editions e ON e.instrument_id=i.id
        JOIN official_sources s ON s.id=e.source_id
        WHERE s.verification='verified' AND e.source_status IN ('official_reference','verified_document')
    """

    @router.get("/catalogue")
    def catalogue(q: str = Query("", max_length=160), kind: str = Query("", max_length=32),
                  domain_id: int | None = Query(None, ge=0), offset: int = Query(0, ge=0)):
        with closing(connect(path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(select + """
                AND (? = '' OR instr(lower(i.title), lower(?)) > 0)
                AND (? = '' OR i.kind = ?)
                AND (? IS NULL OR i.domain_id = ?)
                ORDER BY i.title, i.id, e.edition LIMIT 50 OFFSET ?
                """, (q.strip(), q.strip(), kind, kind, domain_id, domain_id, offset)).fetchall()
            return {"items": [dict(row) for row in rows]}

    @router.get("/catalogue/{instrument_id}/{edition}")
    def detail(instrument_id: str, edition: str):
        with closing(connect(path)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(select + " AND i.id=? AND e.edition=?", (instrument_id, edition)).fetchone()
            if not row:
                raise HTTPException(404, "Official reference unavailable")
            item = dict(row)
            item["provisions"] = []
            if row["source_status"] == "verified_document":
                provisions = db.execute(
                    """SELECT reference, parent_reference, heading, exact_text, first_page, last_page
                       FROM legal_provisions WHERE instrument_id=? AND edition=? AND verified_on IS NOT NULL
                       ORDER BY first_page, rowid""", (instrument_id, edition),
                )
                item["provisions"] = [dict(provision) for provision in provisions]
            return item
    return router

def link_verified_edition(path: Path, instrument_id: str, document_key: str, version: str) -> None:
    """Publish an already verified archival edition under a registered instrument."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", version):
        raise ValueError("Use a URL-safe edition key of at most 80 characters")
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        item = db.execute(
            """SELECT v.id, d.source_id, v.official_url, v.retrieved_at, d.verified_on, d.sha256
               FROM source_versions v JOIN ingested_documents d ON d.source_version_id=v.id
               JOIN official_sources s ON s.id=d.source_id
               JOIN legal_instruments i ON i.id=?
               WHERE v.document_key=? AND v.version=? AND v.verification='verified'
               AND s.verification='verified' AND d.verified_on IS NOT NULL
               AND (i.kind || ':' || d.category) IN
                   ('act:legislation','rule:legislation','regulation:legislation',
                    'judgment:judgments','legal_aid:legal_aid','remedy:legal_aid')""",
            (instrument_id, document_key, version),
        ).fetchone()
        if item is None:
            raise ValueError("A compatible verified archival edition and registered instrument are required")
        version_id, source_id, url, retrieved, verified, digest = item
        existing = db.execute(
            "SELECT document_version_id FROM legal_source_editions WHERE instrument_id=? AND edition=?",
            (instrument_id, version),
        ).fetchone()
        if existing and existing[0] != version_id:
            raise ValueError("This edition key already refers to different evidence")
        db.execute(
            """INSERT OR IGNORE INTO legal_source_editions
               VALUES (?, ?, ?, ?, ?, ?, 'verified_document', ?, ?)""",
            (instrument_id, version, source_id, url, retrieved, verified, digest, version_id),
        )
