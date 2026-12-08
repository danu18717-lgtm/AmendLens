from contextlib import closing
from datetime import date
from hashlib import sha256 as hash_text
import json
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .database import connect
from .knowledge import sha256

Reference = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ReviewedProvision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference: Reference
    parent_reference: Reference | None = None
    heading: str | None = None
    first_page: int = Field(ge=1, strict=True)
    last_page: int = Field(ge=1, strict=True)
    start_offset: int = Field(ge=0, strict=True)
    end_offset: int = Field(ge=1, strict=True)
    text_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class ProvisionManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    verified_on: date
    provisions: list[ReviewedProvision] = Field(min_length=1)


def index_reviewed_provisions(database: Path, dataset: Path, instrument: str, edition: str,
                              manifest_file: Path | ProvisionManifest) -> int:
    """Index operator-reviewed slices of the preserved page text without changing the archive."""
    manifest = (manifest_file if isinstance(manifest_file, ProvisionManifest) else
                ProvisionManifest.model_validate(json.loads(manifest_file.read_text(encoding="utf-8"))))
    with closing(connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        source = db.execute(
            """SELECT d.source_version_id, d.raw_file, d.sha256, d.page_count
               FROM legal_source_editions e JOIN ingested_documents d ON d.source_version_id=e.document_version_id
               JOIN source_versions v ON v.id=d.source_version_id JOIN official_sources s ON s.id=d.source_id
               WHERE e.instrument_id=? AND e.edition=? AND e.source_status='verified_document'
               AND v.verification='verified' AND s.verification='verified' AND e.sha256=d.sha256""",
            (instrument, edition),
        ).fetchone()
        if not source:
            raise ValueError("Indexing requires a linked verified archival edition")
        source_id, relative_file, digest, page_count = source
        root = dataset.resolve()
        archive = (root / relative_file).resolve()
        if not archive.is_relative_to(root) or not archive.is_file() or digest != manifest.sha256 or sha256(archive) != digest:
            raise ValueError("Archive or manifest checksum does not match the verified edition")
        for item in manifest.provisions:
            if not item.first_page <= item.last_page <= page_count:
                raise ValueError(f"Page range is outside the verified edition for {item.reference}")
            pages = db.execute(
                """SELECT text, review_flags_json FROM document_pages
                   WHERE source_version_id=? AND page_number BETWEEN ? AND ? ORDER BY page_number""",
                (source_id, item.first_page, item.last_page),
            ).fetchall()
            if len(pages) != item.last_page - item.first_page + 1 or any(json.loads(flags) for _, flags in pages):
                raise ValueError(f"Unavailable or extraction-flagged page for {item.reference}")
            slices = [text for text, _ in pages]
            if item.start_offset >= len(slices[0]) or item.end_offset > len(slices[-1]):
                raise ValueError(f"Offsets are outside the page text for {item.reference}")
            if len(slices) == 1:
                exact_text = slices[0][item.start_offset:item.end_offset]
            else:
                slices[0] = slices[0][item.start_offset:]
                slices[-1] = slices[-1][:item.end_offset]
                exact_text = "\n".join(slices)
            if not exact_text.strip():
                raise ValueError(f"Empty text slice for {item.reference}")
            if item.text_sha256 and hash_text(exact_text.encode("utf-8")).hexdigest() != item.text_sha256:
                raise ValueError(f"Extraction differs from the reviewed text for {item.reference}")
            values = (instrument, edition, item.reference, item.parent_reference, item.heading, exact_text,
                      item.first_page, item.last_page, manifest.verified_on.isoformat())
            existing = db.execute(
                """SELECT instrument_id, edition, reference, parent_reference, heading, exact_text,
                          first_page, last_page, verified_on FROM legal_provisions
                   WHERE instrument_id=? AND edition=? AND reference=?""", values[:3],
            ).fetchone()
            if existing and existing != values:
                raise ValueError(f"A different reviewed provision is already indexed for {item.reference}")
            db.execute("INSERT OR IGNORE INTO legal_provisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", values)
    return len(manifest.provisions)
