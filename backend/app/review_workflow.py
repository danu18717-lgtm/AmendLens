import hashlib
import json
import re
import sqlite3

from .constitution_extract import build_lines, rule_boundary, visible_spans

RULE = "unique-visible-marker-v2"


def assess_page(page, spans, notes, operations, starts):
    spans = visible_spans(page, spans)
    boundary = rule_boundary(page)
    def boxes(marker):
        if not marker or not boundary:
            return []
        matches = []
        for line in build_lines(spans):
            if not any(token == marker for token, _ in line.markers) or line.y >= boundary:
                continue
            matches.extend({"bbox": span["bbox"], "line": line.text.strip()} for span in spans
                           if span["text"].strip().replace("\uf02a", "*") == marker
                           and abs(span["origin"][1] - line.y) <= 9)
        return matches
    counts = {}
    for note in notes:
        counts[note["marker"]] = counts.get(note["marker"], 0) + 1
    for note in notes:
        found = boxes(note["marker"])
        candidates = json.loads(note["candidates"])
        complete = operations.get(note["id"], False)
        category = "requires_manual_review"
        reason = "Multiple markers or targets, repeated footer number, or no explicit amendment operation."
        if not candidates:
            category, reason = "unresolved", "No same-page body target; preserve the original footer for review."
        elif len(candidates) == len(found) == 1 and counts[note["marker"]] == 1 and complete:
            scope = candidates[0]
            structural = scope.startswith("Part ") or scope.endswith(" Schedule")
            broad = scope.startswith(("Subheading", "Preamble"))
            text = found[0]["line"].upper()
            if starts.get(scope) != note["page"]:
                reason = "Target starts on another page; verify continuation and enclosing provision."
            elif not broad and (not structural or re.search(r"\b(?:PART|CHAPTER|SCHEDULE)\b", text)):
                category, reason = "high_confidence_automated", "One visible marker, one footer number, one candidate and explicit amendment metadata."
            else:
                reason = "A broad scope requires checking the marker against the actual heading."
        yield note["id"], category, RULE, reason, json.dumps(found, ensure_ascii=False)


def assess_index(db, source_id, document):
    db.row_factory = sqlite3.Row
    notes_by_page = {}
    for row in db.execute("SELECT * FROM constitution_notes WHERE source_version_id=?", (source_id,)):
        notes_by_page.setdefault(row["page"], []).append(row)
    operations = dict(db.execute(
        """SELECT c.note_id, MIN(c.operation IS NOT NULL) FROM constitution_changes c
           JOIN constitution_notes n ON n.id=c.note_id WHERE n.source_version_id=? AND c.status='extracted'
           GROUP BY c.note_id""", (source_id,)
    ).fetchall())
    starts = dict(db.execute("SELECT reference,first_page FROM constitution_units WHERE source_version_id=?", (source_id,)).fetchall())
    for number, notes in notes_by_page.items():
        row = db.execute("SELECT spans_json FROM document_pages WHERE source_version_id=? AND page_number=?",
                         (source_id, number)).fetchone()
        db.executemany("INSERT INTO review_assessments VALUES (?,?,?,?,?)",
                       assess_page(document[number - 1], json.loads(row[0]), notes, operations, starts))


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def apply_decision(db, note_id, decision):
    if decision["action"] in ("reject", "unresolved"):
        db.execute("DELETE FROM constitution_changes WHERE note_id=? AND status='verified'", (note_id,))
    elif decision["action"] == "correct":
        db.execute("DELETE FROM constitution_changes WHERE note_id=? AND amendment_number=? AND status='verified'",
                   (note_id, decision["amendment"]))
    if decision["action"] in ("approve", "correct"):
        db.execute(
            """INSERT INTO constitution_changes (note_id,amendment_number,act_name,amendment_year,
               effective_date,section,operation,target,status)
               SELECT note_id,amendment_number,act_name,amendment_year,effective_date,section,operation,?,'verified'
               FROM constitution_changes WHERE note_id=? AND status='extracted' AND amendment_number=?
               AND operation IS NOT NULL AND NOT EXISTS(SELECT 1 FROM constitution_changes published
                   WHERE published.note_id=? AND published.amendment_number=? AND published.target=?
                   AND published.status='verified') LIMIT 1""",
            (decision["target"], note_id, decision["amendment"], note_id, decision["amendment"], decision["target"]),
        )


def replay_audit(db, source_id):
    db.row_factory = sqlite3.Row
    for row in db.execute("""SELECT a.*,n.id AS note_id,n.original_text FROM review_audit a JOIN constitution_notes n
        ON n.source_version_id=a.source_version_id AND n.page=a.page AND n.ordinal=a.ordinal
        WHERE a.source_version_id=? ORDER BY a.id""", (source_id,)):
        if text_hash(row["original_text"]) != row["note_hash"]:
            continue
        if row["target"] and not db.execute(
            "SELECT 1 FROM constitution_units WHERE source_version_id=? AND reference=?", (source_id, row["target"])
        ).fetchone():
            continue
        if row["amendment"] and not db.execute(
            "SELECT 1 FROM constitution_changes WHERE note_id=? AND amendment_number=? AND status='extracted' AND operation IS NOT NULL",
            (row["note_id"], row["amendment"]),
        ).fetchone():
            continue
        apply_decision(db, row["note_id"], row)
