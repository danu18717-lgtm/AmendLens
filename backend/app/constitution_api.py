import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from .database import connect

UNITS = "reference,parent,kind,title,first_page,last_page,printed_page,omitted"
CHANGES = """SELECT c.id, c.amendment_number, c.act_name, c.amendment_year,
  c.effective_date, c.section, c.operation, c.target, c.status, n.id AS evidence_id,
  n.page, n.last_page AS evidence_last_page, n.printed_page, n.marker, n.original_text,
  u.kind AS target_kind, v.official_url
  FROM constitution_changes c JOIN constitution_notes n ON n.id=c.note_id
  JOIN source_versions v ON v.id=n.source_version_id
  JOIN constitution_units u ON u.source_version_id=n.source_version_id AND u.reference=c.target
  WHERE n.source_version_id=? AND c.status='verified'"""


def constitution_router(database: Path) -> APIRouter:
    api = APIRouter(prefix="/api/constitution", tags=["Constitution"])

    @contextmanager
    def catalog():
        with closing(connect(database)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            record = db.execute(
                """SELECT i.source_version_id, i.statistics, v.title, v.version, v.official_url, v.sha256, d.edition_as_of
                   FROM constitution_index i JOIN source_versions v ON v.id=i.source_version_id
                   JOIN ingested_documents d ON d.source_version_id=i.source_version_id
                   WHERE v.verification='verified' ORDER BY d.edition_as_of DESC LIMIT 1"""
            ).fetchone()
            if record is None:
                raise HTTPException(503, "Constitution index unavailable")
            yield db, dict(record)

    def summary(record):
        return {key: value for key, value in record.items() if key != "statistics"}

    def article_record(db, source_id, number):
        row = db.execute(
            f"SELECT {UNITS},original_text FROM constitution_units WHERE source_version_id=? AND kind='article' AND reference=?",
            (source_id, number.strip().upper()),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Article not found")
        return dict(row)

    def units_below(db, source_id, reference):
        return [dict(row) for row in db.execute(
            f"""WITH RECURSIVE child AS (
                SELECT {UNITS} FROM constitution_units WHERE source_version_id=? AND parent=?
                UNION ALL SELECT {','.join('u.' + c for c in UNITS.split(','))}
                FROM constitution_units u JOIN child c ON u.parent=c.reference WHERE u.source_version_id=?
            ) SELECT * FROM child ORDER BY first_page, reference""", (source_id, reference, source_id)
        )]

    def changes_for_article(db, source_id, article, descendants):
        refs = {article["reference"], *(unit["reference"] for unit in descendants)}
        scopes = set()
        parent = article["parent"]
        while parent:
            scopes.add(parent)
            row = db.execute("SELECT parent FROM constitution_units WHERE source_version_id=? AND reference=?",
                             (source_id, parent)).fetchone()
            parent = row["parent"] if row else None
        return [dict(row) | {"scope": "containing_structure" if row["target"] in scopes else "article"}
                for row in db.execute(CHANGES + " ORDER BY c.amendment_year, n.page, n.ordinal, c.target", (source_id,))
                if row["target"] in refs or row["target"] in scopes]

    @api.get("/statistics")
    def statistics():
        with catalog() as (db, record):
            verified, numbers, footnotes = db.execute(
                """SELECT COUNT(*),COUNT(DISTINCT c.amendment_number),COUNT(DISTINCT c.note_id)
                   FROM constitution_changes c JOIN constitution_notes n ON n.id=c.note_id
                   WHERE n.source_version_id=? AND c.status='verified'""", (record["source_version_id"],),
            ).fetchone()
            return json.loads(record["statistics"]) | {
                "source": summary(record), "verified_mappings": verified,
                "verified_amendment_numbers": numbers, "reviewed_footnotes": footnotes,
            }

    @api.get("/articles")
    def search_articles(q: str = Query("", max_length=200), limit: int = Query(30, ge=1, le=100),
                        offset: int = Query(0, ge=0), part: str = Query("", max_length=20)):
        terms = " ".join(q.casefold().split())
        article_query = terms.removeprefix("article ").upper()
        with catalog() as (db, record):
            rows = db.execute(
                f"""SELECT {UNITS} FROM constitution_units WHERE source_version_id=? AND kind='article'
                   AND (?='' OR parent=? OR substr(parent,1,length(?)+3)=? || ' / ')
                   AND (reference=? OR instr(lower(title),?)>0 OR instr(normalized_text,?)>0)
                   ORDER BY (reference=?) DESC, (instr(lower(title),?)>0) DESC,
                   CAST(reference AS INTEGER),reference LIMIT ? OFFSET ?""",
                (record["source_version_id"], part, part, part, part, article_query, terms, terms, article_query, terms, limit, offset),
            )
            return {"items": [dict(row) for row in rows], "source": summary(record), "limit": limit, "offset": offset}

    @api.get("/articles/{number}")
    def article(number: str):
        with catalog() as (db, record):
            source_id = record["source_version_id"]
            found = article_record(db, source_id, number)
            children = units_below(db, source_id, found["reference"])
            display = dict(db.execute("SELECT reference,text FROM constitution_unit_display WHERE source_version_id=? AND substr(reference,1,?)=?",
                                      (source_id, len(found["reference"]), found["reference"])).fetchall())
            found["display_text"] = display[found["reference"]]
            fields = [
                dict(row) for row in db.execute(
                    "SELECT reference,original_text FROM constitution_units WHERE source_version_id=? AND substr(reference,1,?)=?",
                    (source_id, len(found["reference"]), found["reference"]),
                )
            ]
            excerpts = {row["reference"]: row["original_text"] for row in fields}
            for item in children:
                item["original_text"] = excerpts[item["reference"]]
                item["display_text"] = display[item["reference"]]
            history = changes_for_article(db, source_id, found, children)
            stats = json.loads(record["statistics"])
            return found | {"source": summary(record), "clauses": children, "history": history,
                            "verification": "sample_reviewed" if found["reference"] in stats["visually_reviewed_articles"]
                            else "extracted_from_verified_edition"}

    @api.get("/articles/{number}/footnotes")
    def article_footnotes(number: str):
        history = article(number)["history"]
        return {"items": list({row["evidence_id"]: row for row in history}.values())}

    @api.get("/articles/{number}/amendments")
    def article_amendments(number: str):
        return {"items": article(number)["history"]}

    @api.get("/amendments")
    def amendments(number: int | None = Query(None, ge=1), year: int | None = Query(None, ge=1900, le=2100),
                   operation: str | None = Query(None, max_length=24)):
        with catalog() as (db, record):
            rows = db.execute(CHANGES + """
                AND (? IS NULL OR c.amendment_number=?) AND (? IS NULL OR c.amendment_year=?)
                AND (? IS NULL OR c.operation=?) ORDER BY c.amendment_year, c.amendment_number, n.page, n.ordinal, c.target
                """, (record["source_version_id"], number, number, year, year, operation, operation))
            grouped = {}
            for row in rows:
                entry = grouped.setdefault(row["amendment_number"], {
                    "number": row["amendment_number"], "name": row["act_name"], "year": row["amendment_year"],
                    "changes": [],
                })
                entry["changes"].append(dict(row))
            return {"items": list(grouped.values()), "scope": "reviewed_index_subset"}

    @api.get("/amendments/{number}")
    def amendment(number: int):
        items = amendments(number, None, None)["items"]
        if not items:
            raise HTTPException(404, "Amendment not in reviewed index")
        return items[0]

    @api.get("/amendments/{number}/articles")
    def amendment_articles(number: int):
        found = amendment(number)
        with catalog() as (db, record):
            matched = {}
            for change in found["changes"]:
                reference = change["target"]
                if change["target_kind"] in ("part", "chapter"):
                    for item in units_below(db, record["source_version_id"], reference):
                        if item["kind"] == "article":
                            matched.setdefault(item["reference"], item | {"scope": "containing_structure"})
                elif change["target_kind"] not in ("preamble", "schedule"):
                    reference = reference.split("(")[0].split(" ")[0]
                    item = article_record(db, record["source_version_id"], reference)
                    item.pop("original_text")
                    matched[reference] = item | {"scope": "article"}
            return {"items": list(matched.values())}

    @api.get("/evidence/{evidence_id}")
    def evidence(evidence_id: int):
        with catalog() as (db, record):
            row = db.execute("SELECT * FROM constitution_notes WHERE source_version_id=? AND id=?",
                             (record["source_version_id"], evidence_id)).fetchone()
            if not row:
                raise HTTPException(404, "Footnote not found")
            result = dict(row)
            result["candidates"] = json.loads(result["candidates"])
            return result | {"source": summary(record), "pdf_url": f"{record['official_url']}#page={result['page']}"}

    @api.get("/structure")
    def structure():
        with catalog() as (db, record):
            rows = db.execute(
                f"""SELECT {UNITS} FROM constitution_units WHERE source_version_id=?
                   AND kind IN ('part','chapter','schedule') ORDER BY first_page, rowid""", (record["source_version_id"],)
            )
            return {"items": [dict(row) for row in rows], "source": summary(record)}

    @api.get("/structure/{reference:path}")
    def structure_unit(reference: str):
        with catalog() as (db, record):
            source_id = record["source_version_id"]
            row = db.execute(
                f"""SELECT {UNITS},original_text FROM constitution_units WHERE source_version_id=?
                   AND reference=? AND kind IN ('part','chapter','schedule')""", (source_id, reference)
            ).fetchone()
            if not row:
                raise HTTPException(404, "Structure not found")
            return dict(row) | {"source": summary(record), "children": units_below(db, source_id, reference)}

    return api
