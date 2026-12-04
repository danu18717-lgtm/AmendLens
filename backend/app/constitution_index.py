import hashlib
import json
import re
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import pymupdf

from .constitution_extract import FIRST_PAGE, LAST_PAGE, amendment_references, extract_structure, join_reviewed_continuation, title_of
from .database import DATA, connect, default_database, initialize
from .knowledge import sha256

from .review_workflow import assess_index, replay_audit

PROFILE_SHA256 = "c2e0f5f7a670d362038190d6792a688a37c25b3918b62f924cb7fe7444ae2608"


def encode(value):
    return json.dumps(value, ensure_ascii=False)


def reviewed_metadata(note, review, by_marker):
    if "ibid_marker" not in review:
        return next(change for change in amendment_references("\n".join(note.lines))
                    if change["number"] == review["amendment"])
    previous, = by_marker[(note.page, review["ibid_marker"])]
    if previous.ordinal >= note.ordinal:
        raise ValueError("Reviewed ibid. reference must point to an earlier note on the same page")
    base = next(change for change in amendment_references("\n".join(previous.lines))
                if change["number"] == review["amendment"])
    text = " ".join(" ".join(note.lines).split())
    if not re.search(r"\bibid\.", text, re.I):
        raise ValueError("Reviewed ibid. source wording is absent")
    synthetic = re.sub(r"(s\.\s*\d+)\s*,?\s*ibid\.", r"by the " + base["name"] + r", \1", text, count=1)
    resolved, = amendment_references(synthetic)
    return resolved


def build_constitution_index(database: Path, root: Path = DATA) -> dict | None:
    manifest = (root / "metadata" / "constitution-review.json").read_bytes()
    review = json.loads(manifest)
    if review["sha256"] != PROFILE_SHA256:
        raise ValueError("Reviewed mappings do not match the extraction profile")
    digest = hashlib.sha256(manifest)
    for file in ("constitution_extract.py", "constitution_index.py", "constitution_schema.sql", "review_workflow.py", "review_schema.sql"):
        digest.update(Path(__file__).with_name(file).read_bytes())
    revision = digest.hexdigest()
    with closing(connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """SELECT v.id,d.raw_file FROM source_versions v JOIN ingested_documents d ON d.source_version_id=v.id
               WHERE v.document_key='constitution-en' AND v.sha256=? AND v.verification='verified'""",
            (PROFILE_SHA256,),
        ).fetchone()
        if not row:
            return None
        source_id, raw_file = row
        existing = db.execute("SELECT statistics FROM constitution_index WHERE source_version_id=? AND revision=?",
                              (source_id, revision)).fetchone()
        if existing:
            return json.loads(existing[0])
        path = root / raw_file
        if sha256(path) != PROFILE_SHA256:
            raise ValueError("Archive differs from the reviewed English Constitution")
        spans = ((page, json.loads(data)) for page, data in db.execute(
            """SELECT page_number,spans_json FROM document_pages WHERE source_version_id=?
               AND page_number BETWEEN ? AND ? ORDER BY page_number""", (source_id, FIRST_PAGE, LAST_PAGE)))
        with pymupdf.open(path) as document:
            units, notes, duplicate_count = extract_structure(document, spans)
        for continuation in review.get("continuations", []):
            join_reviewed_continuation(notes, continuation["page"], continuation["marker"])
        by_marker = defaultdict(list)
        for note in notes:
            by_marker[(note.page, note.marker)].append(note)
        approvals = defaultdict(list)
        for item in review["mappings"]:
            note, = by_marker[(item["page"], item["marker"])]
            anchors = {item["anchor"]} if "anchor" in item else set(item["targets"])
            if not anchors <= note.candidates or not set(item["targets"]) <= units.keys():
                raise ValueError(f"Reviewed target no longer matches the page layout: {item}")
            metadata = reviewed_metadata(note, item, by_marker)
            approvals[(note.page, note.ordinal)].append((metadata, item["targets"]))

        db.execute("DELETE FROM constitution_index WHERE source_version_id=?", (source_id,))
        db.execute("INSERT INTO constitution_index VALUES (?, ?, '{}')", (source_id, revision))
        pending = dict(units)
        while pending:
            ready = [unit for unit in pending.values() if unit.parent not in pending]
            if not ready:
                raise ValueError("Cycle in extracted provision hierarchy")
            for unit in ready:
                original = "\n".join(unit.lines)
                normalized = " ".join(original.casefold().split())
                omitted = bool(re.search(r"\.\]\s*\.?\s*—\s*(?:Omitted|Repealed)\b", original, re.I))
                db.execute("INSERT INTO constitution_units VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           (source_id, unit.reference, unit.parent, unit.kind, title_of(unit), original, normalized,
                            unit.first_page, unit.last_page, unit.printed_page, omitted,))
                db.execute("INSERT INTO constitution_unit_display VALUES (?,?,?)",
                           (source_id, unit.reference, "\n".join(unit.display_lines)))
                del pending[unit.reference]
        note_statuses = Counter()
        all_references = []
        approved_changes = 0
        for note in notes:
            original = "\n".join(note.lines)
            refs = amendment_references(original)
            all_references.extend(change["number"] for change in refs)
            approval = approvals.get((note.page, note.ordinal))
            single = bool(note.marker and len(note.candidates) == 1 and len(by_marker[(note.page, note.marker)]) == 1)
            status = "reviewed" if approval else "candidate" if single else "unresolved"
            note_statuses[status] += 1
            note_id = db.execute(
                "INSERT INTO constitution_notes VALUES (NULL,?,?,?,?,?,?,?,?,?)",
                (source_id, note.page, note.last_page, note.printed_page, note.ordinal, note.marker,
                 original, encode(sorted(note.candidates)), status),
            ).lastrowid
            for change in refs:
                save_change(db, note_id, change, None, "extracted")
            for change, targets in approval or []:
                for target in targets:
                    save_change(db, note_id, change, target, "verified")
                    approved_changes += 1
        with pymupdf.open(path) as document:
            assess_index(db, source_id, document)
        replay_audit(db, source_id)
        stats = {
            "source_version_id": source_id, "language": "en", "kannada_status": "text_layer_requires_remediation",
            "unit_counts": dict(sorted(Counter(unit.kind for unit in units.values()).items())),
            "page_range": [FIRST_PAGE, LAST_PAGE], "footnotes_detected": len(notes),
            "amendment_references_extracted": len(all_references), "unique_amendment_numbers_extracted": len(set(all_references)),
            "verified_amendment_numbers": len({change["number"] for group in approvals.values() for change, _ in group}),
            "verified_mappings": approved_changes, "reviewed_footnotes": note_statuses["reviewed"],
            "unreviewed_single_target_candidates": note_statuses["candidate"],
            "unresolved_footnotes": note_statuses["unresolved"], "duplicate_structure_candidates": duplicate_count,
            "persisted_duplicate_provision_keys": 0, "visually_reviewed_articles": review["articles"],
        }
        db.execute("UPDATE constitution_index SET statistics=? WHERE source_version_id=?", (encode(stats), source_id))
        return stats


def save_change(db, note_id, change, target, status):
    db.execute("INSERT INTO constitution_changes VALUES (NULL,?,?,?,?,?,?,?,?,?)",
               (note_id, change["number"], change["name"], change["year"], change["effective"],
                change["section"], change["operation"], target, status))


if __name__ == "__main__":
    database = default_database()
    initialize(database)
    result = build_constitution_index(database)
    if result is None:
        raise SystemExit("Seed the reviewed official PDF before building the constitutional index")
    print(json.dumps(result, indent=2))
