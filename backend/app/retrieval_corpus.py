"""Read-only evidence snapshot. Search text and source excerpts have separate fields."""
from contextlib import closing
from dataclasses import asdict, dataclass
from hashlib import file_digest, sha256
from pathlib import Path
import json
import sqlite3
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Evidence:
    id: str
    document: str
    version: int
    title: str
    provision: str
    kind: str
    excerpt: str
    parent: str | None
    heading: str
    first_page: int
    last_page: int
    url: str
    language: str
    jurisdiction: str
    effective_date: str | None
    lifecycle: str
    verification: str
    source_hash: str
    domain_ids: tuple[int, ...]
    amendment: int | None = None
    printed_page: str | None = None


@dataclass(frozen=True)
class Corpus:
    evidence: tuple[Evidence, ...]
    fingerprint: str
    references: tuple[dict, ...]
    exclusions: tuple[str, ...]


def load_corpus(database: Path, data_root: Path) -> Corpus:
    """Refresh from a consistent read transaction. A changed archive fails closed."""
    data_root = data_root.resolve()
    evidence = []
    excluded = []
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        versions = db.execute("""
            SELECT v.*, d.raw_file, d.sha256 AS archive_hash, d.languages_json
            FROM source_versions v JOIN ingested_documents d ON d.source_version_id=v.id
            JOIN official_sources s ON s.id=d.source_id
            WHERE v.verification='verified' AND s.verification='verified'
              AND d.verified_on IS NOT NULL
        """).fetchall()
        version_by_id = {}
        for row in versions:
            url = urlsplit(row["official_url"])
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                excluded.append(f"Source {row['id']}: invalid official URL")
                continue
            path = (data_root / row["raw_file"]).resolve()
            if not path.is_relative_to(data_root) or not path.is_file():
                excluded.append(f"Source {row['id']}: archive unavailable")
                continue
            with path.open("rb") as stream:
                actual = file_digest(stream, "sha256").hexdigest()
            if actual != row["sha256"] or actual != row["archive_hash"]:
                raise ValueError(f"Source {row['id']} archive hash mismatch")
            version_by_id[row["id"]] = row

        for row in db.execute("""
            WITH RECURSIVE omitted(version, reference) AS (
                SELECT source_version_id, reference FROM constitution_units WHERE omitted=1
                UNION
                SELECT u.source_version_id, u.reference FROM constitution_units u
                JOIN omitted o ON o.version=u.source_version_id AND o.reference=u.parent
            )
            SELECT u.* FROM constitution_units u
            WHERE kind IN ('article','clause','subclause','proviso','explanation','schedule','preamble')
              AND NOT EXISTS (SELECT 1 FROM omitted o
                WHERE o.version=u.source_version_id AND o.reference=u.reference)
        """):
            source = version_by_id.get(row["source_version_id"])
            if source is None or source["document_key"] != "constitution-en" or not row["original_text"].strip():
                continue
            evidence.append(make_evidence(
                source, f"constitution:{source['id']}:{row['reference']}", row["reference"],
                row["kind"], row["original_text"], row["parent"], row["title"],
                row["first_page"], row["last_page"], "en", "indexed_edition",
                "indexed_verified_edition", (0,), printed_page=row["printed_page"],
            ))

        admitted = {(item.version, item.provision) for item in evidence}
        for row in db.execute("""
            SELECT DISTINCT n.source_version_id, n.page, n.last_page, n.printed_page, n.ordinal,
                   n.original_text, c.amendment_number, c.target, c.act_name, c.effective_date
            FROM constitution_changes c JOIN constitution_notes n ON n.id=c.note_id
            WHERE c.status='verified' AND n.status='reviewed' AND c.target IS NOT NULL
        """):
            source = version_by_id.get(row["source_version_id"])
            if source is None or (source["id"], row["target"]) not in admitted:
                continue
            identity = (f"amendment-note:{source['id']}:{row['page']}:{row['ordinal']}:"
                        f"{row['amendment_number']}:{row['target']}")
            evidence.append(make_evidence(
                source, identity, row["target"], "reviewed_amendment_note", row["original_text"],
                row["target"], row["act_name"], row["page"], row["last_page"], "en",
                "historical_change", "reviewed_mapping", (0,), row["amendment_number"],
                row["printed_page"], row["effective_date"],
            ))

        references = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='legal_source_editions'").fetchone():
            references = [dict(row) for row in db.execute("""
                SELECT i.id, i.title, i.kind, i.domain_id, e.edition, e.official_url
                FROM legal_source_editions e JOIN legal_instruments i ON i.id=e.instrument_id
                JOIN official_sources s ON s.id=e.source_id
                WHERE e.source_status='official_reference' AND s.verification='verified'
                ORDER BY i.id,e.edition
            """)]
            for row in db.execute("""
                SELECT p.*,i.kind,i.domain_id,i.lifecycle,i.operation,e.document_version_id,e.sha256
                FROM legal_provisions p JOIN legal_source_editions e USING(instrument_id,edition)
                JOIN legal_instruments i ON i.id=p.instrument_id
                WHERE p.verified_on IS NOT NULL AND e.source_status='verified_document'
                  AND e.verified_on IS NOT NULL
            """):
                source = version_by_id.get(row["document_version_id"])
                if source is None or source["sha256"] != row["sha256"] or not row["exact_text"].strip():
                    continue
                languages = json.loads(source["languages_json"])
                if languages not in (["en"], ["kn"]):
                    continue
                evidence.append(make_evidence(
                    source, f"legal:{source['id']}:{row['instrument_id']}:{row['edition']}:{row['reference']}",
                    row["reference"], row["kind"], row["exact_text"], row["parent_reference"],
                    row["heading"] or "", row["first_page"], row["last_page"], languages[0],
                    row["lifecycle"] if row["operation"] == "in_force" else "unassessed",
                    "verified_provision", (row["domain_id"],),
                ))

    ordered = tuple(sorted(evidence, key=lambda item: item.id))
    encoded = json.dumps([asdict(item) for item in ordered], sort_keys=True, ensure_ascii=False)
    return Corpus(ordered, sha256(encoded.encode()).hexdigest(), tuple(references), tuple(excluded))


def make_evidence(source, identity, provision, kind, excerpt, parent, heading, first_page,
                  last_page, language, lifecycle, verification, domains, amendment=None,
                  printed_page=None, effective_date=None):
    return Evidence(
        id=identity, document=source["document_key"], version=source["id"], title=source["title"],
        provision=provision, kind=kind, excerpt=excerpt, parent=parent, heading=heading,
        first_page=first_page, last_page=last_page, url=source["official_url"], language=language,
        jurisdiction=source["jurisdiction"], effective_date=effective_date, lifecycle=lifecycle,
        verification=verification, source_hash=source["sha256"], domain_ids=domains,
        amendment=amendment, printed_page=printed_page,
    )