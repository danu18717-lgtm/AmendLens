import hmac
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pymupdf
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from .database import DATA, connect
from .review_workflow import apply_decision, text_hash

QUEUE = """SELECT n.*,a.category,a.rule,a.reason,a.markers_json,v.version,v.sha256,v.official_url,d.raw_file,
   (SELECT MAX(id) FROM review_audit WHERE source_version_id=n.source_version_id AND page=n.page
    AND ordinal=n.ordinal AND note_hash=review_note_hash(n.original_text)) AS last_decision,
   CASE WHEN EXISTS(SELECT 1 FROM constitution_changes WHERE note_id=n.id AND status='verified')
      THEN 'manually_verified' ELSE a.category END AS confidence
   FROM constitution_notes n JOIN review_assessments a ON a.note_id=n.id
   JOIN source_versions v ON v.id=n.source_version_id
   JOIN ingested_documents d ON d.source_version_id=v.id WHERE v.verification='verified'"""


class Decision(BaseModel):
    action: Literal["approve", "correct", "reject", "unresolved"]
    target: str | None = Field(None, max_length=120)
    amendment: int | None = Field(None, ge=1)
    justification: str = Field(min_length=12, max_length=1600)
    last_decision: int | None
    note_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


def review_token(authorization: str = Header("")) -> None:
    secret = os.getenv("AMENDLENS_REVIEW_TOKEN", "")
    if len(secret) < 24:
        raise HTTPException(503, "Reviewer access is disabled")
    scheme, _, supplied = authorization.partition(" ")
    if scheme.lower() != "bearer" or not hmac.compare_digest(secret.encode(), supplied.encode()):
        raise HTTPException(401, "Reviewer authentication required")


def admin_router(database: Path) -> APIRouter:
    router = APIRouter()
    protected = {"dependencies": [Depends(review_token)]}

    @contextmanager
    def opened():
        with closing(connect(database)) as db, db:
            db.row_factory = sqlite3.Row
            db.create_function("review_note_hash", 1, text_hash, deterministic=True)
            yield db

    def record(db, note_id):
        row = db.execute(QUEUE + " AND n.id=?", (note_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Footnote not found")
        return row

    @router.get("/review", response_class=HTMLResponse, include_in_schema=False)
    def page():
        return HTMLResponse(Path(__file__).with_name("review_admin.html").read_text(encoding="utf-8"),
                            headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})

    @router.get("/api/review/summary", **protected)
    def summary():
        with opened() as db:
            unit_counts = dict(db.execute("SELECT kind,COUNT(*) FROM constitution_units GROUP BY kind").fetchall())
            extracted, unique = db.execute(
                "SELECT COUNT(*),COUNT(DISTINCT amendment_number) FROM constitution_changes WHERE status='extracted'"
            ).fetchone()
            verified, coverage = db.execute(
                "SELECT COUNT(*),COUNT(DISTINCT amendment_number) FROM constitution_changes WHERE status='verified'"
            ).fetchone()
            rows = list(db.execute(QUEUE))
            statuses = {}
            for row in rows:
                status = classification(db, row)
                statuses[status] = statuses.get(status, 0) + 1
            versions = [dict(row) for row in db.execute(
                """SELECT document_key,version,sha256 FROM source_versions v
                   JOIN constitution_index i ON i.source_version_id=v.id AND v.verification='verified'"""
            )]
            return {"articles": unit_counts.get("article", 0), "footnotes": len(rows),
                    "extracted_amendment_references": extracted, "unique_extracted_amendments": unique,
                    "manually_verified_links": verified, "automatically_validated_links": 0,
                    "public_amendment_numbers": coverage, "pending_review": statuses.get("requires_manual_review", 0)
                    + statuses.get("high_confidence_automated", 0), "categories": statuses, "sources": versions}

    @router.get("/api/review/notes", **protected)
    def notes(page: int | None = Query(None, ge=1), offset: int = Query(0, ge=0),
              confidence: Literal["manually_verified", "high_confidence_automated", "requires_manual_review", "unresolved"] | None = None):
        with opened() as db:
            rows = db.execute(QUEUE + " AND (? IS NULL OR n.page=?) ORDER BY n.page,n.ordinal",
                              (page, page))
            return [{"id": row["id"], "page": row["page"], "marker": row["marker"],
                     "confidence": classification(db, row), "candidates": json.loads(row["candidates"])} for row in rows
                    if not confidence or classification(db, row) == confidence][offset:offset + 30]

    @router.get("/api/review/notes/{note_id}", **protected)
    def detail(note_id: int):
        with opened() as db:
            row = record(db, note_id)
            return {key: row[key] for key in ("id", "page", "marker", "version", "sha256", "official_url",
                                              "original_text", "rule", "reason", "last_decision")} | {
                "note_hash": text_hash(row["original_text"]), "confidence": classification(db, row),
                "candidates": json.loads(row["candidates"]), "markers": json.loads(row["markers_json"]),
                "amendments": [dict(result) for result in db.execute(
                    """SELECT amendment_number,act_name,amendment_year,operation,section,effective_date,target,status
                       FROM constitution_changes WHERE note_id=? ORDER BY status,amendment_number""", (note_id,))],
                "audit": [dict(result) for result in db.execute(
                    """SELECT action,target,amendment,reviewer,justification,created_at FROM review_audit
                       WHERE source_version_id=? AND page=? AND ordinal=? AND note_hash=? ORDER BY id DESC""",
                    (row["source_version_id"], row["page"], row["ordinal"], text_hash(row["original_text"])))],
            }

    @router.get("/api/review/notes/{note_id}/page.png", **protected)
    def image(note_id: int):
        with opened() as db:
            row = record(db, note_id)
        path = (DATA / row["raw_file"]).resolve()
        if not path.is_relative_to((DATA / "raw" / "constitution").resolve()) or not path.is_file():
            raise HTTPException(404, "Archived PDF is unavailable")
        with pymupdf.open(path) as document:
            pdf_page = document[row["page"] - 1]
            for candidate in json.loads(row["markers_json"]):
                rect = pymupdf.Rect(candidate["bbox"]) + (-2, -1, 2, 1)
                pdf_page.draw_rect(rect, color=(.85, .4, 0), width=1.1)
            png = pdf_page.get_pixmap(matrix=pymupdf.Matrix(1.35, 1.35)).tobytes("png")
        return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})

    @router.post("/api/review/notes/{note_id}/decision", **protected)
    def decide(note_id: int, request: Decision):
        with opened() as db:
            db.execute("BEGIN IMMEDIATE")
            row = record(db, note_id)
            digest = text_hash(row["original_text"])
            if row["last_decision"] != request.last_decision or digest != request.note_hash:
                raise HTTPException(409, "Footnote was changed. Reload it before deciding.")
            target, amendment = None, None
            if request.action in ("approve", "correct"):
                target, amendment = request.target, request.amendment
                unit = db.execute("SELECT 1 FROM constitution_units WHERE source_version_id=? AND reference=?",
                                  (row["source_version_id"], target)).fetchone()
                if not unit or (request.action == "approve" and target not in json.loads(row["candidates"])):
                    raise HTTPException(422, "Select an indexed candidate or use Correct for an alternative")
                entry = db.execute(
                    """SELECT 1 FROM constitution_changes WHERE note_id=? AND amendment_number=?
                       AND status='extracted' AND operation IS NOT NULL""", (note_id, amendment)
                ).fetchone()
                if not entry:
                    raise HTTPException(422, "Select an explicit amendment and operation extracted from this footnote")
            justification = request.justification.strip()
            if len(justification) < 12:
                raise HTTPException(422, "Record the evidence supporting the decision")
            values = {"action": request.action, "target": target, "amendment": amendment}
            db.execute("""INSERT INTO review_audit VALUES (NULL,?,?,?,?,?,?,?,?,?,?)""",
                       (row["source_version_id"], row["page"], row["ordinal"], digest, request.action,
                        target, amendment, justification, os.getenv("AMENDLENS_REVIEWER", "local-reviewer"),
                        datetime.now(timezone.utc).isoformat()))
            apply_decision(db, note_id, values)
        return {"status": "recorded"}

    return router


def classification(db, row):
    if row["last_decision"] is not None:
        action = db.execute("SELECT action FROM review_audit WHERE id=?", (row["last_decision"],)).fetchone()[0]
        if action in ("reject", "unresolved"):
            return "unresolved"
    return row["confidence"]
