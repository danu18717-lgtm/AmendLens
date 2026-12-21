import re
import sqlite3
from pathlib import Path
from .database import default_database

NORMATIVE_JUDGE = re.compile(r"\b(?:good or bad|right or wrong|was it (?:good|bad|justified|fair))\b", re.I)
AMENDMENT_NUM_RE = re.compile(
    r"\b(?:amendment\s*(?:no\.?\s*)?(\d+)|(\d+)(?:st|nd|rd|th)\s+(?:constitutional\s+)?amendment)\b"
    r"|(\d+)ನೇ\s+ತಿದ್ದುಪಡಿ",
    re.I,
)


def extract_amendment_number(text: str) -> int | None:
    m = AMENDMENT_NUM_RE.search(text)
    if not m:
        return None
    for g in m.groups():
        if g:
            return int(g)
    return None


def lookup_amendment(amendment_number: int, db_path: Path | None = None) -> dict | None:
    path = db_path or default_database()
    if not path.exists():
        return None
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            """
            SELECT DISTINCT c.amendment_number, c.act_name, c.amendment_year, c.effective_date,
                   c.operation, c.target, n.page, n.printed_page, n.original_text
            FROM constitution_changes c
            JOIN constitution_notes n ON n.id = c.note_id
            WHERE c.amendment_number = ?
            ORDER BY n.page, n.ordinal
            """,
            (amendment_number,),
        ).fetchall()
    finally:
        con.close()
    if not rows:
        return None
    act_name = next((r["act_name"] for r in rows if r["act_name"]), f"Constitution ({amendment_number}th Amendment) Act")
    year = next((r["amendment_year"] for r in rows if r["amendment_year"]), None)
    eff = next((r["effective_date"] for r in rows if r["effective_date"]), None)
    targets = sorted({r["target"] for r in rows if r["target"]})
    ops = sorted({r["operation"] for r in rows if r["operation"]})
    notes = [r["original_text"].strip() for r in rows if r["original_text"]]
    pages = sorted({r["page"] for r in rows if r["page"]})
    return {
        "amendment_number": amendment_number,
        "act_name": act_name,
        "year": year,
        "effective_date": eff,
        "targets": targets,
        "operations": ops,
        "notes": notes[:5],
        "pages": pages[:5],
    }


def format_amendment_answer(info: dict | None, amendment_number: int, language: str, normative: bool = False) -> str:
    if info is None:
        return (
            f"Amendment {amendment_number} is not recorded in the verified edition of the Indian Constitution."
            if language == "en"
            else f"ತಿದ್ದುಪಡಿ {amendment_number} ಭಾರತೀಯ ಸಂವಿಧಾನದ ಪರಿಶೀಲಿತ ಆವೃತ್ತಿಯಲ್ಲಿ ದಾಖಲಾಗಿಲ್ಲ."
        )
    prefix = ""
    if normative:
        prefix = (
            "AmendLens provides neutral constitutional information and does not judge whether an amendment was good or bad.\n\n"
            if language == "en"
            else "AmendLens ತಟಸ್ಥ ಸಾಂವಿಧಾನಿಕ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ನೀಡುತ್ತದೆ; ತಿದ್ದುಪಡಿ ಸರಿ ಅಥವಾ ತಪ್ಪು ಎಂದು ನಿರ್ಣಯಿಸುವುದಿಲ್ಲ.\n\n"
        )
    title = info["act_name"]
    if info["year"] and str(info["year"]) not in title:
        title = f"{title} ({info['year']})"
    lines = [f"**{title}**"]
    if info["effective_date"]:
        lines.append(f"Effective date: {info['effective_date']}" if language == "en" else f"ಜಾರಿಗೆ ಬಂದ ದಿನಾಂಕ: {info['effective_date']}")
    if info["operations"]:
        lines.append(f"Changes: {', '.join(info['operations'])}")
    if info["targets"]:
        lines.append(f"Affected provisions: {', '.join(info['targets'][:10])}")
    if info["notes"]:
        lines.append("Official footnote(s):\n" + "\n".join(f"- {n}" for n in info["notes"][:3]))
    if info["pages"]:
        lines.append(f"Source: Constitution of India (PDF pages {', '.join(map(str, info['pages']))})")
    return prefix + "\n".join(lines)
