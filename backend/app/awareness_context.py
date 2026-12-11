"""Verbatim evidence selection and rendering for the awareness API."""
import re
from dataclasses import asdict

from .awareness_routing import article_root
from .awareness_prompts import conversational_instructions, instructions, normalization_instructions
from .llm_providers import SYSTEM, wire
from .retrieval_lexical import normalize, tokens

CLAUSE_SPLIT_RE = re.compile(
    r"(?=(?:^|\n)\s*(?:\(\d+[a-z]?\)|(?:Provided\s+(?:further\s+|also\s+)?that|Explanation|Exception)\b))",
    re.I,
)
IMPORTANT_CLAUSE_RE = re.compile(
    r"\b(?:provided\s+(?:further\s+|also\s+)?that|except(?:ion)?|unless|subject to|shall not|"
    r"explanation|punish\w*|imprison\w*|fine|penalt\w*|refund|appeal|complaint|jurisdiction)\b",
    re.I,
)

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


def extract_clause_excerpt(excerpt: str, query_text: str, max_chars: int = 1200) -> str:
    """Select verbatim clause/subsection spans preserving conditions, exceptions, and provenance."""
    if len(excerpt) <= max_chars:
        return excerpt
    query_tokens = set(tokens(normalize(query_text)))
    clauses = [part.strip() for part in CLAUSE_SPLIT_RE.split(excerpt) if part.strip()]
    if len(clauses) <= 1:
        sentences = re.split(r"(?<=[.;:])\s+", excerpt)
        chosen: list[str] = []
        used = 0
        for idx, sentence in enumerate(sentences):
            important = (
                idx == 0
                or bool(IMPORTANT_CLAUSE_RE.search(sentence))
                or bool(query_tokens & set(tokens(normalize(sentence))))
            )
            if important and used + len(sentence) + (5 if chosen else 0) <= max_chars:
                chosen.append(sentence)
                used += len(sentence) + (5 if chosen else 0)
        if not chosen:
            cut = excerpt[:max_chars].rsplit(" ", 1)[0]
            return cut if len(cut) >= 200 else excerpt[:max_chars]
        return " ... ".join(chosen) if len(chosen) > 1 else chosen[0]

    scored = []
    for idx, clause in enumerate(clauses):
        score = 4 if idx == 0 else 0
        if IMPORTANT_CLAUSE_RE.search(clause):
            score += 3
        score += len(query_tokens & set(tokens(normalize(clause)))) * 2
        scored.append((score, idx, clause))

    picked: list[tuple[int, str]] = []
    used = 0
    for _score, idx, clause in sorted(scored, key=lambda item: (-item[0], item[1])):
        if len(clause) > max_chars and not picked:
            cut = clause[:max_chars].rsplit(" ", 1)[0]
            return cut if len(cut) >= 200 else clause[:max_chars]
        sep = 5 if picked else 0
        if used + len(clause) + sep <= max_chars:
            picked.append((idx, clause))
            used += len(clause) + sep
    picked.sort(key=lambda item: item[0])
    return "\n...\n".join(clause for _, clause in picked)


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
