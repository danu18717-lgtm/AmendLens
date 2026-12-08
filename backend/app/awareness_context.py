"""Verbatim evidence selection and rendering for the awareness API."""
import re
from dataclasses import asdict

from .awareness_routing import article_root
from .awareness_prompts import conversational_instructions, instructions, normalization_instructions
from .llm_providers import SYSTEM, wire

VERIFIED = {"indexed_verified_edition", "reviewed_mapping", "archived_original_act", "verified_provision"}


def verified_rows(rows):
    seen = set()
    for row in rows:
        if row["verification"] not in VERIFIED:
            continue
        identity = (row["document"], row["version"], row["source_hash"], row["provision"], row["kind"],
                    row.get("amendment"), row["first_page"], row["last_page"], " ".join(row["excerpt"].split()))
        if identity not in seen:
            seen.add(identity)
            yield row


def provider_context(sources, corpus):
    """Keep whole indexed units, including separately indexed qualifications."""
    selected = {row["id"]: row for row in sources}
    roots = {(row["version"], article_root(row["provision"])) for row in sources}
    for entry in corpus:
        if (entry.document == "constitution-en" and entry.verification == "indexed_verified_edition"
                and (entry.version, article_root(entry.provision)) in roots):
            selected.setdefault(entry.id, asdict(entry))
    rows = list(verified_rows(selected.values()))
    # A contained provision can share the enclosing quotation when it's the same
    # edition and page range. Never splice passages or strip proviso markers.
    kept = {row["id"]: row for row in rows if not any(
        other["document"] == row["document"] and other["version"] == row["version"]
        and other["source_hash"] == row["source_hash"]
        and (row["provision"].startswith(other["provision"] + "(")
             or row["provision"].startswith(other["provision"] + " "))
        and other["first_page"] <= row["first_page"] <= row["last_page"] <= other["last_page"]
        and len(other["excerpt"]) > len(row["excerpt"]) and row["excerpt"] in other["excerpt"]
        for other in rows)}
    return kept


def amendment_support(rows, corpus):
    """Find indexed wording for each reviewed target in the same edition."""
    targets = {(row["version"], row["provision"]) for row in rows if row["verification"] == "reviewed_mapping"}
    return {item.id: asdict(item) for item in corpus
            if item.document == "constitution-en" and item.verification == "indexed_verified_edition"
            and (item.version, item.provision) in targets}


def input_estimate(provider, packet, schema, *, versioned=False):
    """Conservative local input estimate (token-scaled for Groq, UTF-8 byte bound for pilot adapters)."""
    framing = {"openai": 288, "anthropic": 320, "gemini": 352, "groq": 320}.get(provider, 256)
    if packet.get("query_normalization"):
        system = normalization_instructions()
    elif "question" in packet:
        system = conversational_instructions()
    else:
        system = instructions(packet) if versioned else SYSTEM
    total_bytes = sum(len(wire(part).encode("utf-8")) for part in (packet, schema, system))
    if provider == "groq":
        return (total_bytes + 2) // 3 + framing
    return total_bytes + framing


def answer_text(language, rows, status, summary):
    lines = []
    for row in rows:
        target = row["provision"]
        amendment = row.get("amendment")
        pages = str(row["first_page"])
        if row["last_page"] != row["first_page"]:
            pages += f'–{row["last_page"]}'
        citation = f'{row["title"]}, {"PDF ಪುಟ" if language == "kn" else "PDF p."} {pages} [{row["id"]}]'
        act = row.get("heading", "") if row["kind"] == "reviewed_amendment_note" else row["title"]
        year = re.search(r",\s*(\d{4})\b", act)
        suffix = f" ({year[1]})" if year else ""
        if row["kind"] == "reviewed_amendment_note":
            label = (f"ಅನುಚ್ಛೇದ {target} ಮತ್ತು ತಿದ್ದುಪಡಿ {amendment}{suffix} ನಡುವಿನ ಪರಿಶೀಲಿತ ಸಂಬಂಧ"
                     if language == "kn" else
                     f"Reviewed relationship between Article {target} and Amendment {amendment}{suffix}")
            if date := row.get("effective_date"):
                label += (f". ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಾದ ಜಾರಿಗೆ ಬಂದ ದಿನಾಂಕ {date}"
                          if language == "kn" else f". Effective date recorded in the footnote {date}")
        elif row["kind"] == "archived_amendment_act_section":
            label = (f"ತಿದ್ದುಪಡಿ {amendment}{suffix}, ಕಲಂ {target.removeprefix('Section ')}"
                     if language == "kn" else f"Amendment {amendment}{suffix}, {target}")
        elif row["document"] == "constitution-en" and re.match(r"^\d", target):
            label = f'{"ಅನುಚ್ಛೇದ" if language == "kn" else "Article"} {target}'
            if heading := row.get("heading"):
                label += f" — {heading}"
        else:
            label = f'{row["title"]} — {target}'
        # The evidence array always carries the full excerpt. Avoid an isolated
        # fragment of a long legal unit in the answer summary.
        excerpt = row["excerpt"].strip()
        if len(excerpt) <= 1200:
            label += f'\n“{excerpt}”'
        lines.append(f"{label}\n{citation}")
    if language == "kn" and any(row["document"] == "constitution-en" for row in rows):
        lines.insert(0, "ಉಲ್ಲೇಖಗಳು ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಮೂಲಪಠ್ಯದಿಂದ ಬಂದಿವೆ.")
    if status not in {"verified_lookup", "verified_excerpt"} or not lines:
        lines.insert(0, summary)
    return "\n\n".join(lines)
