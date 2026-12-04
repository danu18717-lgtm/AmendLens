"""Citizen directory for Act identity, reviewed constitutional links and source units."""
import json
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from .constitution_api import CHANGES, UNITS
from .constitution_extract import search_form
from .database import DATA, connect

METADATA = DATA / "metadata"
ACTS = json.loads((METADATA / "amendment-acts.json").read_text(encoding="utf-8"))
SCHEDULE_TITLES = {
    'Third Schedule': 'Forms of Oaths or Affirmations',
    'Fourth Schedule': 'Allocation of seats in the Council of States',
    'Fifth Schedule': 'Provisions as to the Administration and Control of Scheduled Areas and Scheduled Tribes',
    'Sixth Schedule': 'Provisions as to the Administration of Tribal Areas',
    'Eighth Schedule': 'Languages',
    'Ninth Schedule': 'Validation of certain Acts and Regulations',
    'Tenth Schedule': 'Provisions as to disqualification on ground of defection',
    'Eleventh Schedule': 'Powers, authority and responsibilities of Panchayats',
    'Twelfth Schedule': 'Powers, authority and responsibilities of Municipalities, etc.',
}
RIGHT_GROUPS = ((14, 18, "equality"), (19, 22, "freedom"), (23, 24, "exploitation"),
                (25, 28, "religion"), (29, 30, "culture"), (32, 35, "remedies"))


def rights_group(reference):
    base = int(re.match(r"\d+", reference)[0])
    return next((name for first, last, name in RIGHT_GROUPS if first <= base <= last), "other")


def discovery_router(database: Path) -> APIRouter:
    router = APIRouter(prefix="/api/constitution", tags=["Knowledge directory"])

    @contextmanager
    def opened():
        with closing(connect(database)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            source = db.execute(
                """SELECT v.id, v.title, v.version, v.official_url, v.sha256, d.edition_as_of, d.verified_on
                   FROM constitution_index i JOIN source_versions v ON v.id=i.source_version_id
                   JOIN ingested_documents d ON d.source_version_id=v.id
                   WHERE v.verification='verified' ORDER BY d.edition_as_of DESC LIMIT 1"""
            ).fetchone()
            if source is None:
                raise HTTPException(503, "Verified constitution index unavailable")
            yield db, dict(source)

    def changes(db, source):
        return [dict(row) for row in db.execute(CHANGES + " ORDER BY n.page,n.ordinal,c.target", (source["id"],))]

    def directory(db, source, reviewed):
        by_number = {}
        # Each identity must have an actual named Act in the pinned edition or a verified official copy.
        for row in db.execute("""SELECT c.amendment_number,c.act_name,c.amendment_year,n.page
            FROM constitution_changes c JOIN constitution_notes n ON n.id=c.note_id
            WHERE n.source_version_id=? AND c.status='extracted' ORDER BY n.page,n.ordinal,c.id""", (source["id"],)):
            n = row["amendment_number"]
            by_number.setdefault(n, {"number": n, "name": row["act_name"], "year": row["amendment_year"],
                "identity_url": f"{source['official_url']}#page={row['page']}", "identity_basis": "official_footnote"})
        for item in ACTS:
            n = item["number"]
            by_number[n] = by_number.get(n, {}) | item | {
                "identity_url": item["act_url"], "identity_basis": "official_act",
            }
        counts = {}
        for row in reviewed:
            number = row["amendment_number"]
            counts[number] = counts.get(number, 0) + 1
        return [item | {"mapping_count": counts.get(number, 0),
                        "document_status": "official_link" if item.get("act_url") else "unavailable"}
                for number, item in sorted(by_number.items())]

    @router.get("/directory")
    def list_directory(q: str = Query("", max_length=200), number: int | None = Query(None, ge=1),
                       year: int | None = Query(None, ge=1900, le=2100), operation: str = Query("", max_length=32),
                       article: str = Query("", max_length=12), status: str = Query("", max_length=24)):
        with opened() as (db, source):
            reviewed = changes(db, source)
            approved_scopes = set()
            if article:
                article = article.strip().upper()
                key = article
                while key and key not in approved_scopes:
                    approved_scopes.add(key)
                    parent = db.execute("SELECT parent FROM constitution_units WHERE source_version_id=? AND reference=?",
                                        (source["id"], key)).fetchone()
                    key = parent[0] if parent else None
            matches = {row["amendment_number"] for row in reviewed if
                (not operation or row["operation"] == operation) and (not article or
                row["target"] in approved_scopes or row["target"].split("(")[0].split(" ")[0] == article)}
            items = directory(db, source, reviewed)
            return {"items": [item for item in items
                if (not q.strip() or str(item["number"]) == search_form(q).removeprefix("amendment ") or search_form(q) in
                    search_form(item["name"] + " " + (item.get("subject") or "")))
                and (number is None or item["number"] == number) and (year is None or item["year"] == year)
                and (not (operation or article) or item["number"] in matches)
                and (status != "mapped" or item["mapping_count"] > 0)
                and (status != "pending" or item["mapping_count"] == 0)
                and (status != "unavailable" or item["document_status"] == "unavailable")],
                "source": source, "total_verified_identities": len(items)}

    def detail_unit(db, source, reference):
        row = db.execute(f"""SELECT {UNITS},original_text FROM constitution_units
            WHERE source_version_id=? AND reference=?""", (source["id"], reference)).fetchone()
        if row is None:
            return None
        result = dict(row)
        if result["kind"] == "schedule":
            result['subject_title'] = SCHEDULE_TITLES.get(reference)
            lines = result["original_text"].splitlines()
            anchor = next((line for line in lines[:6] if re.match(r"^\s*[(\[]\s*Articles?\b", line)), "")
            text = re.sub(r"\([^()]*\)", "", anchor.strip("(["))
            result["related_articles"] = list(dict.fromkeys(re.findall(r"\b\d{1,3}[A-Z]{0,3}\b", text)))
        result["pdf_url"] = f"{source['official_url']}#page={result['first_page']}"
        return result

    @router.get("/directory/{number}")
    def amendment(number: int):
        with opened() as (db, source):
            reviewed = changes(db, source)
            entry = next((item for item in directory(db, source, reviewed) if item["number"] == number), None)
            if entry is None:
                raise HTTPException(404, "No verified Act identity")
            history = [row for row in reviewed if row["amendment_number"] == number]
            targets = [detail_unit(db, source, key) for key in dict.fromkeys(row["target"] for row in history)]
            original_pages = []
            if number == 100:
                original_pages = [dict(row) for row in db.execute("""SELECT page_number,text FROM document_pages
                    WHERE source_version_id=? AND page_number BETWEEN 382 AND 400 ORDER BY page_number""", (source["id"],))]
            return entry | {"changes": history, "targets": [unit for unit in targets if unit], "source": source,
                            "original_pages": original_pages}

    @router.get("/parts/{roman}")
    def part(roman: str):
        with opened() as (db, source):
            reference = "Part " + roman.upper()
            if detail_unit(db, source, reference) is None:
                raise HTTPException(404, "Part not found")
            items = [dict(row) for row in db.execute(f"""WITH RECURSIVE descendants(reference) AS (
                SELECT ? UNION ALL SELECT u.reference FROM constitution_units u JOIN descendants x
                ON u.parent=x.reference WHERE u.source_version_id=?)
                SELECT {UNITS} FROM constitution_units WHERE source_version_id=? AND kind='article'
                AND reference IN (SELECT reference FROM descendants)
                ORDER BY first_page, CAST(reference AS INTEGER), reference""", (reference, source["id"], source["id"]))]
            if roman.upper() == "III":
                for item in items:
                    item["group"] = rights_group(item["reference"])
            return {"items": items, "source": source}

    @router.get("/units/{reference:path}")
    def unit(reference: str):
        with opened() as (db, source):
            item = detail_unit(db, source, reference)
            if item is None:
                raise HTTPException(404, "Provision not found")
            keys = {reference}
            if item["kind"] in ("article", "part", "chapter"):
                keys.update(row[0] for row in db.execute("""WITH RECURSIVE children(reference) AS (
                    SELECT ? UNION ALL SELECT u.reference FROM constitution_units u JOIN children c
                    ON u.parent=c.reference WHERE u.source_version_id=?) SELECT reference FROM children""",
                    (reference, source["id"])))
                parent = item["parent"]
                if parent:
                    keys.add(parent)
            children = [detail_unit(db, source, key) for key in sorted(keys)
                        if key != reference and (key.startswith(reference + "(") if item['kind'] == 'article'
                        else re.fullmatch(r'\d+[A-Z]{0,3}', key))]
            if item['kind'] != 'article':
                keys = {reference}
            return item | {"source": source, "children": children,
                           "history": [row for row in changes(db, source) if row["target"] in keys]}

    @router.get("/discover")
    def search(q: str = Query(min_length=1, max_length=200)):
        key = search_form(q)
        if not key:
            return {"articles": [], "amendments": [], "units": []}
        with opened() as (db, source):
            article_number = key.removeprefix("article ").upper()
            amendment_number = key.removeprefix("amendment ")
            units = [dict(row) for row in db.execute(f"""SELECT {UNITS} FROM constitution_units
                WHERE source_version_id=? AND kind IN ('article','part','schedule','preamble')
                AND (reference=? OR instr(lower(title),?)>0 OR instr(normalized_text,?)>0)
                ORDER BY reference=? DESC,instr(lower(title),?)>0 DESC,first_page LIMIT 65""",
                (source["id"], article_number, key, key, article_number, key))]
            found = [item for item in directory(db, source, changes(db, source))
                     if str(item["number"]) == amendment_number or key in
                     search_form(item["name"] + " " + (item.get("subject") or ""))]
            return {"articles": [item for item in units if item["kind"] == "article"][:25],
                    "units": [item for item in units if item["kind"] != "article"][:20],
                    "amendments": found[:25], "source": source}

    return router
