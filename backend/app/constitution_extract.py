"""Layout profile and extraction for the reviewed September 2026 English PDF."""
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

FIRST_PAGE, LAST_PAGE = 32, 381
PRINT_RAISED = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
ARTICLE = re.compile(r"^(\d{1,3}[A-Z]{0,3})\.\s*(.*)")
NUMBERED = re.compile(r"^\((\d+[A-Z]{0,2}|[a-z]{1,5})\)")
HEADING = re.compile(r"^(PART [IVXLCDM]+[A-Z]?|CHAPTER [IVXLCDM]+[A-Z]?)(?=\s|[.\]—–-]|$)")
SCHEDULE = re.compile(r"^((?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH) SCHEDULE)\b")
FOOTNOTE = re.compile(r"^(\d{1,2})(?:\.\s*|\s+(?=(?:Ins|Subs|Added|Omitted|Repealed)\b))|^([*\uf02a]+)\s*")
ACT = re.compile(r"\bConstitution\s*\(([A-Za-z\s\-–]+ Amendment)\)\s*Act\s*,?\s*(\d{4})", re.I)
OPS = {
    "ins": "insertion", "inserted": "insertion", "added": "insertion",
    "subs": "substitution", "substituted": "substitution", "omitted": "omission",
    "repealed": "repeal", "renumbered": "renumbering", "re-numbered": "renumbering",
    "modified": "modification", "amended": "modification",
}
OP = re.compile(r"\b(" + "|".join(OPS) + r")\b", re.I)
ORDINALS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINAL_TENS = "twentieth thirtieth fortieth fiftieth sixtieth seventieth eightieth ninetieth".split()


@dataclass
class Line:
    text: str
    x: float
    y: float
    bold: bool
    italic: bool
    markers: list[tuple[str, int]]


@dataclass
class Unit:
    reference: str
    kind: str
    title: str
    parent: str | None
    first_page: int
    last_page: int
    printed_page: str | None
    lines: list[str] = field(default_factory=list)
    display_lines: list[str] = field(default_factory=list)


@dataclass
class Note:
    page: int
    last_page: int
    printed_page: str | None
    ordinal: int
    marker: str | None
    lines: list[str]
    candidates: set[str] = field(default_factory=set)


def build_lines(spans: list[dict]) -> list[Line]:
    """Group native lines, then reunite adjacent fragments on a shared baseline."""
    groups = defaultdict(list)
    for span in spans:
        if span["text"].strip():
            groups[(span["block"], span["line"])].append(span)
    nearby = []
    for group in sorted(groups.values(), key=lambda items: max(s["origin"][1] for s in items)):
        baseline = max(span["origin"][1] for span in group)
        if nearby and abs(nearby[-1][0] - baseline) <= 1:
            nearby[-1][1].extend(group)
        else:
            nearby.append((baseline, group.copy()))
    import pymupdf

    result = []
    for baseline, group in nearby:
        group.sort(key=lambda s: s["bbox"][0])
        text = ""
        marks = []
        previous_right = None
        for span in group:
            if previous_right is not None and span["bbox"][0] - previous_right > 1.5:
                text += " "
            value = span["text"]
            token = value.strip().translate(SUPERSCRIPTS).replace("\uf02a", "*")
            raised = baseline - span["origin"][1] > 2 or span["flags"] & pymupdf.TEXT_FONT_SUPERSCRIPT
            if raised and re.fullmatch(r"\d{1,2}|\*{1,2}", token):
                marks.append((token, len(text)))
            text += value
            previous_right = span["bbox"][2]
        result.append(Line(text, group[0]["bbox"][0], baseline,
                           any(s["flags"] & pymupdf.TEXT_FONT_BOLD for s in group),
                           any(s["flags"] & pymupdf.TEXT_FONT_ITALIC for s in group), marks))
    return result


def display_line(line: Line) -> str:
    text = line.text
    for marker, offset in reversed(line.markers):
        if marker.isdigit():
            text = text[:offset] + marker.translate(PRINT_RAISED) + text[offset + len(marker):]
    return text


def visible_spans(page, spans: list[dict]) -> list[dict]:
    """Exclude text painted over by a later opaque white rectangle."""
    masks = [(drawing["seqno"], drawing["rect"] + (-1, -1, 1, 1)) for drawing in page.get_drawings()
             if drawing["fill"] == (1.0, 1.0, 1.0) and drawing["fill_opacity"] == 1
             and drawing["rect"].width > 20 and drawing["rect"].height > 4]
    if not masks:
        return spans
    hidden = set()
    shown = set()
    for trace in page.get_texttrace():
        for code, _, origin, _ in trace["chars"]:
            if code == 32:
                continue
            anchor = (round(origin[0], 1), round(origin[1], 1), chr(code))
            if any(seq > trace["seqno"] and rect.contains(origin) for seq, rect in masks):
                hidden.add(anchor)
            else:
                shown.add(anchor)
    hidden -= shown
    return [span for span in spans if not span["text"] or
            (*map(lambda point: round(point, 1), span["origin"]), span["text"][0]) not in hidden]

def rule_boundary(page) -> float | None:
    lines = [drawing["rect"] for drawing in page.get_drawings()]
    candidates = [rect for rect in lines if rect.height <= 1 and abs(rect.x0 - 79.7) <= 2
                  and .69 * page.rect.width <= rect.width <= .74 * page.rect.width and rect.y0 > 250]
    if not candidates:
        return None
    return min(candidates, key=lambda rect: (abs(rect.width - 434.2), -rect.y0)).y0

def heading_text(line: Line) -> str:
    text = line.text
    if line.markers:
        marker, offset = line.markers[0]
        if not text[:offset].strip():
            tail = text[offset + len(marker):].lstrip()
            if re.match(r"\[|\(|\d{1,3}[A-Z]{0,3}\.", tail):
                text = tail
    return text.lstrip(" [")


def amendment_number(name: str) -> int | None:
    words = re.findall("[a-z]+", name.lower())
    if words[-1:] == ["amendment"]:
        words.pop()
    total = 0
    if words[:2] == ["one", "hundred"]:
        total, words = 100, words[2:]
        if words[:1] == ["and"]:
            words = words[1:]
    elif words == ["one", "hundredth"]:
        return 100
    if len(words) == 1 and words[0] in ORDINAL_TENS:
        return total + (ORDINAL_TENS.index(words[0]) + 2) * 10
    if len(words) == 2 and words[0] in TENS and words[1] in ORDINALS[:9]:
        return total + (TENS.index(words[0]) + 2) * 10 + ORDINALS.index(words[1]) + 1
    if len(words) == 1 and words[0] in ORDINALS:
        return total + ORDINALS.index(words[0]) + 1
    return None


def amendment_references(text: str) -> list[dict]:
    text = " ".join(text.split())
    matches = list(ACT.finditer(text))
    results = []
    previous = 0
    for index, match in enumerate(matches):
        number = amendment_number(match[1])
        prefix = text[previous:match.start()]
        following = text[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        previous = match.end()
        ops = list(OP.finditer(prefix))
        section = re.match(r"\s*,?\s*(?:s\.|sections?)\s*(\d+[A-Za-z]?(?:\([^)]+\))*)", following, re.I)
        dates = re.findall(r"w\s*\.\s*e\s*\.\s*f\s*\.\s*(\d{1,2})\s*[-.–]\s*(\d{1,2})\s*[-.–]\s*(\d{4})", following, re.I)
        effective = None
        if len(set(dates)) == 1:
            day, month, year = map(int, dates[0])
            try:
                effective = date(year, month, day).isoformat()
            except ValueError:
                pass
        if number is not None:
            results.append({"number": number, "name": match[0], "year": int(match[2]),
                            "section": section[1] if section else None, "effective": effective,
                            "operation": OPS[ops[-1][1].lower()] if ops else None})
    return results


def extract_structure(document, page_spans):
    units = {}
    notes = []
    part = chapter = article = clause = child = schedule = preamble = None
    duplicate_count = 0
    candidates = defaultdict(set)
    for page_number, spans in page_spans:
        if not FIRST_PAGE <= page_number <= LAST_PAGE:
            continue
        page = document[page_number - 1]
        lines = build_lines(visible_spans(page, spans))
        separator = rule_boundary(page)
        physical_number = str(page_number - 31)
        printed = physical_number if any(
            re.search(rf"(?:^|\s){physical_number}(?:\s|$)", line.text)
            and (line.y < 95 or line.y >= 745)
            for line in lines
        ) else None
        page_notes = []
        for line in lines:
            text = line.text
            if not text.strip() or line.y < 97 or (printed and text.strip() == printed and line.y > 740):
                continue
            if separator and line.y > separator:
                match = FOOTNOTE.match(text.lstrip())
                if match:
                    marker = (match[1] or match[2]).replace("\uf02a", "*")
                    page_notes.append(Note(page_number, page_number, printed, len(page_notes) + 1, marker, [text]))
                elif page_notes:
                    page_notes[-1].lines.append(text)
                else:
                    # A leading footer fragment is retained and cannot acquire an inferred target.
                    page_notes.append(Note(page_number, page_number, printed, 1, None, [text]))
                continue
            cleaned = heading_text(line)
            found_schedule = SCHEDULE.match(cleaned)
            found_heading = HEADING.match(cleaned)
            found_article = ARTICLE.match(cleaned) if not schedule and line.bold else None
            added = None
            if cleaned.strip() == "PREAMBLE":
                preamble = added = Unit("Preamble", "preamble", "Preamble", None, page_number, page_number, printed)
            elif found_schedule:
                name = found_schedule[1].title()
                if name not in units:
                    schedule = added = Unit(name, "schedule", name, None, page_number, page_number, printed)
                    article = clause = child = None
            elif not schedule and found_heading:
                h = found_heading[1].title()
                if h.startswith("Part"):
                    name = "Part " + found_heading[1].split()[-1]
                    part = added = Unit(name, "part", name, None, page_number, page_number, printed)
                    preamble = chapter = article = clause = child = None
                elif part:
                    name = part.reference + " / Chapter " + found_heading[1].split()[-1]
                    chapter = added = Unit(name, "chapter", name, part.reference, page_number, page_number, printed)
                    article = clause = child = None
            elif found_article:
                number, title = found_article.groups()
                parent = chapter or part
                article = added = Unit(number, "article", title, parent.reference if parent else None,
                                      page_number, page_number, printed)
                clause = child = None
            elif not schedule and article and line.italic and not line.bold and line.x >= 185 and len(cleaned.strip()) < 90:
                parent = chapter or part
                key = f"Subheading {page_number}:{round(line.y)}"
                added = Unit(key, "subheading", cleaned.strip(" []"), parent.reference if parent else None,
                             page_number, page_number, printed)
                article = clause = child = None
            elif article and not schedule:
                numbered = NUMBERED.match(cleaned)
                if numbered and numbered[1][0].isdigit():
                    key = article.reference + numbered[0]
                    clause = added = Unit(key, "clause", numbered[0], article.reference, page_number, page_number, printed)
                    child = None
                elif numbered and line.x >= 115:
                    parent = clause or article
                    key = parent.reference + numbered[0]
                    child = added = Unit(key, "subclause", numbered[0], parent.reference, page_number, page_number, printed)
                elif re.match(r"^(?:Provided(?: further| also)? that|Explanation\b)", cleaned, re.I):
                    parent = clause or article
                    kind = "proviso" if cleaned.lower().startswith("provided") else "explanation"
                    key = f"{parent.reference} {kind} {sum(k.startswith(parent.reference + ' ' + kind + ' ') for k in units) + 1}"
                    child = added = Unit(key, kind, kind.title(), parent.reference, page_number, page_number, printed)
            if added:
                if added.reference in units:
                    duplicate_count += 1
                    added = units[added.reference]
                    if added.kind == "article":
                        article = added
                    elif added.kind == "clause":
                        clause = added
                    elif added.kind in {"subclause", "proviso", "explanation"}:
                        child = added
                else:
                    units[added.reference] = added
            active = added or child or clause or article or schedule or chapter or part or preamble
            # Maintain the full Article body and a second, navigable clause view.
            display = display_line(line)
            seen = set()
            for unit in (active, article, clause):
                if unit and unit.reference not in seen:
                    seen.add(unit.reference)
                    unit.lines.append(text)
                    unit.display_lines.append(display)
                    unit.last_page = page_number
            inline_start = None
            if article and clause is None:
                lead = re.search(r"[—–]|(?<=\.)\s*-", text)
                if lead:
                    tail = text[lead.end():].lstrip()
                    inline = re.match(r"^(?:\d{1,2}\[)?\((\d+[A-Z]{0,2})\)", tail)
                    if inline:
                        label = f"({inline[1]})"
                        key = article.reference + label
                        inline_start = len(text.rstrip()) - len(tail.rstrip())
                        clause = Unit(key, "clause", label, article.reference, page_number,
                                      page_number, printed, [tail], [display[inline_start:].lstrip()])
                        units.setdefault(key, clause)
            for marker, offset in line.markers:
                target = clause if inline_start is not None and offset >= inline_start else active
                if target:
                    candidates[(page_number, marker)].add(target.reference)
        for note in page_notes:
            note.candidates = set(candidates[(page_number, note.marker)])
        notes.extend(page_notes)
    return units, notes, duplicate_count


def join_reviewed_continuation(notes: list[Note], page: int, marker: str) -> None:
    """Join a visually adjudicated fragment while retaining both PDF positions."""
    anchors = [note for note in notes if note.page == page and note.marker == marker]
    fragments = [note for note in notes if note.page == page + 1 and note.ordinal == 1 and note.marker is None]
    if len(anchors) != 1 or len(fragments) != 1:
        raise ValueError("Continuation needs one anchor and one leading fragment on adjacent pages")
    anchor, fragment = anchors[0], fragments[0]
    anchor.lines.extend(fragment.lines)
    anchor.last_page = fragment.last_page
    notes.remove(fragment)

def title_of(unit: Unit) -> str:
    if unit.kind == "article":
        text = " ".join(unit.lines)
        match = re.search(rf"\b{re.escape(unit.reference)}\.\s*(.*?)(?:[—–]|(?<=\.)\s*-)", text)
        if match:
            title = match[1].strip()
            title = re.sub(r"^\d{1,2}\s*(?=\[)", "", title).strip("[ ].")
            return title
    return unit.title.strip() or unit.reference


def search_form(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())
