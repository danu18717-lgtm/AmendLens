"""Load the pinned, section-reviewed portion of the statutory catalogue."""
from contextlib import closing
from datetime import date
import json
from pathlib import Path

from .database import connect
from .knowledge import DocumentSpec, checked_url, ingest_pdf, load_registry, raw_path
from .legal_catalogue import link_verified_edition
from .legal_sections import ProvisionManifest, index_reviewed_provisions


def seed_reviewed_statutes(database: Path, root: Path) -> None:
    manifest = root / "metadata" / "reviewed-statutes.json"
    if not manifest.is_file():
        return
    registry = load_registry(root)
    hosts = [host for item in registry.values() if item.get("verification") == "verified" for host in item["hosts"]]
    for entry in json.loads(manifest.read_text(encoding="utf-8")):
        spec = DocumentSpec.model_validate(entry["document"])
        instrument = entry.get("instrument", spec.document_key)
        archive = raw_path(root, spec, spec.sha256)
        if not archive.is_file():
            continue
        notice = checked_url(entry["official_notice"], hosts)
        commenced = date.fromisoformat(entry["commenced_on"]).isoformat()
        reviewed = ProvisionManifest.model_validate({
            "sha256": spec.sha256, "verified_on": spec.verified_on, "provisions": entry["provisions"],
        })
        ingest_pdf(database, root, spec, archive, registry)
        link_verified_edition(database, instrument, spec.document_key, spec.version)
        index_reviewed_provisions(database, root, instrument, spec.version, reviewed)
        with closing(connect(database)) as db, db:
            db.executemany(
                """INSERT OR IGNORE INTO reviewed_provision_commencement
                   VALUES (?, ?, ?, ?, ?)""",
                [(instrument, spec.version, provision.reference, commenced, notice)
                 for provision in reviewed.provisions],
            )
