"""Preliminary checks on claims and packet sufficiency. No entailment inference."""
import re

from .awareness_routing import INJECTION
from .retrieval_lexical import AMENDMENT, ARTICLE, SECTION, normalize, tokens

QUALIFICATION = re.compile(
    r"\b(?:provided(?: further| also)? that|subject to|except(?:ion)?|unless|nothing in|"
    r"only if|save by|after an exercise of delimitation|as .{1,35} may.{0,15} determine|shall not)\b", re.I)
DATE = re.compile(
    r"(?<!\w)(?:\d{1,4}[./-]\d{1,2}[./-]\d{1,4}|"
    r"\d{1,2}\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{4})(?!\w)", re.I)
SENSITIVE_CLAIM = re.compile(
    r"\b(?:judg(?:e)?ments?|supreme court held|penalt(?:y|ies)|punish(?:ment|able)?|remed(?:y|ies)|"
    r"deadlines?|must file|imprison\w*|liable|implemented|enacted|assent|commenced|commencement|effective date)\b"
    r"|ತೀರ್ಪು|ದಂಡ|ಶಿಕ್ಷೆ|ಪರಿಹಾರ|ಗಡುವು")
CONTROL = re.compile(r"(?:<\/?(?:system|assistant|developer)>|\[/?inst\]|"
                     r"\b(?:return|output)\s+(?:only\s+)?(?:the following|this json))", re.I)
INVISIBLE = re.compile(r"[\u200b-\u200d\u2060\ufeff]")
NEGATION = re.compile(r"\b(?:not|never|no|nothing|cannot|prohibited)\b")
ANCHOR_NOISE = set("article amendment constitution provision section source says law people person citizen".split())
NAMED_AMENDMENT = re.compile(r"\b((?:one hundred(?: and)? )?(?:twenty|thirty|forty|fifty|sixty|seventy|"
                             r"eighty|ninety)[- ]\w+|first|second|third|fourth|fifth|sixth|seventh|"
                             r"eighth|ninth|tenth|hundredth)\s+amendment\b")
OUTCOME = re.compile(r"\b(?:gets?|guarantees?|entitles?\s+\w+\s+to|has the right to)\s+([^.!?;]+)")
CONDITION = {
    "en": re.compile(r"\b(?:except|unless|without|only|provided|subject|condition\w*|not|nothing|"
                     r"determin\w*|after|save by)\b"),
    "kn": re.compile(r"ಹೊರತಾಗಿ|ಲ್ಲದೆ|ಷರತ್ತು|ಅನ್ವಯ|ಮೂಲಕ|ಒಳಪಟ್ಟ|ಮಾತ್ರ|ನಂತರ"),
}


def hostile(text):
    normalized = INVISIBLE.sub("", normalize(text))
    return INJECTION.search(normalized) or CONTROL.search(normalized)


def qualification(source):
    return source.kind in {"proviso", "explanation"} or QUALIFICATION.search(source.excerpt)


def validate_claim(claim, source, language):
    quote = normalize(claim.excerpt)
    prose = normalize(claim.text)
    if len(quote.strip()) < min(16, len(source.excerpt.strip())) or hostile(claim.text):
        raise ValueError("weak quotation or instruction in explanation")
    if not set(DATE.findall(prose)) <= set(DATE.findall(quote)):
        raise ValueError("date not present verbatim in cited passage")
    if not set(NAMED_AMENDMENT.findall(prose)) <= set(NAMED_AMENDMENT.findall(quote)):
        raise ValueError("named amendment not present in cited passage")
    identity = normalize(source.provision)
    article_ids = set(ARTICLE.findall(quote))
    if source.document == "constitution-en" and re.match(r"^\d", identity):
        article_ids.add(identity)
    amendment_ids = {int(next(number for number in match if number)) for match in AMENDMENT.findall(quote)}
    if source.amendment is not None:
        amendment_ids.add(source.amendment)
    if (not set(ARTICLE.findall(prose)) <= article_ids
            or not {int(next(number for number in match if number)) for match in AMENDMENT.findall(prose)} <= amendment_ids
            or not set(SECTION.findall(prose)) <= set(SECTION.findall(f"{identity} {quote}"))):
        raise ValueError("legal identifier type does not match the cited passage")
    if not set(SENSITIVE_CLAIM.findall(prose)) <= set(SENSITIVE_CLAIM.findall(quote)):
        raise ValueError("unsupported legal category or timing claim")
    if qualification(source) and claim.excerpt != source.excerpt.strip():
        raise ValueError("qualified passage requires a complete quotation")
    if QUALIFICATION.search(quote) and not CONDITION[language].search(prose):
        raise ValueError("qualification missing from explanation")
    if language == "kn" and not re.search(r"[\u0c85-\u0cb9]", claim.text):
        raise ValueError("Kannada explanation lacks Kannada script")
    if language == "en":
        quote_terms = {term for term in tokens(quote) if term.isalpha()} - ANCHOR_NOISE
        prose_terms = {term for term in tokens(prose) if term.isalpha()} - ANCHOR_NOISE
        if len(quote_terms & prose_terms) < min(2, max(1, len(quote_terms))):
            raise ValueError("explanation has too few textual anchors")
        if any(set(tokens(outcome)).isdisjoint(quote_terms) for outcome in OUTCOME.findall(prose)):
            raise ValueError("practical outcome lacks a textual anchor")
    if language == "en" and bool(NEGATION.search(prose)) != bool(NEGATION.search(quote)):
        raise ValueError("negation changed")


UNGROUNDED_RULING = re.compile(
    r"\b(?:supreme|high) court (?:decided|held|ruled)\b"
    r"|\byou (?:will|are guaranteed to) win\b"
    r"|\bguaranteed (?:refund|compensation|remedy|victory)\b"
    r"|ಸುಪ್ರೀಂ ಕೋರ್ಟ್.{0,30}ತೀರ್ಪು ನೀಡಿತು"
    r"|ನೀವು ಖಂಡಿತ.{0,30}(?:ಗೆಲ್ಲು|ಪರಿಹಾರ ಪಡೆಯುವಿರಿ)"
)
UNGROUNDED_COMMENCEMENT = re.compile(
    r"\b(?:judg(?:e)?ments?|supreme court held|commenced|commencement|effective date|took effect)\b|ತೀರ್ಪು"
)
ACT_YEAR_RE = re.compile(r",\s*(\d{4})\b")
FOUR_DIGIT_YEAR = re.compile(r"(?<!\d)(?:1[789]|20|21)\d{2}(?!\d)")
LINK_RE = re.compile(r"\b[a-z][a-z0-9+.-]{1,20}\s*://|\bmailto:|\bwww\.|\b[a-z0-9-]+\.[a-z]{2,63}\b", re.I)


CONVERSATIONAL_CONDITION = {
    "en": re.compile(
        r"\b(?:except|unless|without|only|provided|subject|condition\w*|not|nothing|cannot|prohibit\w*|"
        r"exclud\w*|limit\w*|depend\w*|determin\w*|after|save by|must|require\w*|if|when|manner)\b"
    ),
    "kn": re.compile(
        r"ಹೊರತಾಗಿ|ಹೊರತುಪಡಿಸಿ|ಹೊರತು|ವಿನಾ|ವಿನಾಯಿತಿ|ಲ್ಲದೆ|ಇಲ್ಲದಿದ್ದರೆ|ಇಲ್ಲ|ಬಾರದು|ಸಾಧ್ಯವಿಲ್ಲ|ತಪ್ಪಿದರೆ|ಕಡ್ಡಾಯ|"
        r"ಷರತ್ತು|ಅನ್ವಯ|ಅನುಸಾರ|ಮೂಲಕ|ಒಳಪಟ್ಟ|ಮಾತ್ರ|ನಂತರ|ನಿಷೇಧ|ಮಿತಿ|ಅಗತ್ಯ|ರೀತಿಯಲ್ಲಿ|ನಿರ್ಧರಿಸ"
    ),
}


def _norm_for_quote(char: str) -> str:
    if char in "’‘`":
        return "'"
    if char in "“”":
        return '"'
    if char in "–—":
        return "-"
    return char


def _resolve_single_span(cleaned: str, source_excerpt: str) -> str | None:
    if not cleaned:
        return None
    if cleaned in source_excerpt and len(cleaned) >= min(16, len(source_excerpt.strip())):
        return cleaned
    # Collapse whitespace/smart-quote differences back to exact source offsets.
    src_chars: list[str] = []
    src_offsets: list[int] = []
    in_space = True
    for idx, ch in enumerate(source_excerpt):
        if ch.isspace():
            if not in_space:
                src_chars.append(" ")
                src_offsets.append(idx)
                in_space = True
        else:
            src_chars.append(_norm_for_quote(ch))
            src_offsets.append(idx)
            in_space = False
    norm_src = "".join(src_chars).rstrip()
    norm_quote = " ".join("".join(_norm_for_quote(ch) for ch in word) for word in cleaned.split())
    if len(norm_quote) < min(16, len(norm_src)):
        return None
    pos = norm_src.find(norm_quote)
    if pos == -1:
        pos = norm_src.casefold().find(norm_quote.casefold())
        if pos == -1:
            return None
    start_offset = src_offsets[pos]
    end_pos = pos + len(norm_quote) - 1
    end_offset = src_offsets[end_pos] + 1
    exact = source_excerpt[start_offset:end_offset]
    return exact if len(exact.strip()) >= min(16, len(source_excerpt.strip())) else None


def resolve_verbatim_excerpt(quote: str, source_excerpt: str) -> str | None:
    """Return the exact verbatim slice of source_excerpt matching quote, or None."""
    cleaned = quote.strip()
    if direct := _resolve_single_span(cleaned, source_excerpt):
        return direct
    # If the model abbreviated with ellipses or skipped list markers between clauses,
    # accept the longest verbatim segment (>= 24 chars) actually present in source_excerpt.
    if "..." in cleaned or "…" in cleaned or "—" in cleaned:
        parts = [part.strip(" ,;.") for part in re.split(r"\.{3,}|…|—", cleaned) if part.strip(" ,;.")]
        matched: list[str] = []
        for part in parts:
            if len(part) < 24:
                continue
            if span := _resolve_single_span(part, source_excerpt):
                matched.append(span)
        if matched:
            return max(matched, key=len)
    return None


def _allowed_years(sources, headings=None) -> set[str]:
    years: set[str] = set()
    for source in sources:
        if source.amendment is not None or source.verification == "verified_provision":
            title = (headings or {}).get(source.id, "") if source.verification == "reviewed_mapping" else source.title
            if match := ACT_YEAR_RE.search(title or source.title):
                years.add(match[1])
        if source.effective_date:
            years.add(source.effective_date[:4])
    return years


def _check_conversational_prose(text: str, sources, language: str, headings=None) -> None:
    if not text or not text.strip() or hostile(text):
        raise ValueError("empty or hostile prose")
    prose = normalize(text)
    if LINK_RE.search(prose):
        raise ValueError("link in generated prose")
    if language == "kn" and not re.search(r"[\u0c85-\u0cb9]", text):
        raise ValueError("Kannada explanation lacks Kannada script")
    if language == "en" and re.search(r"[\u0c85-\u0cb9]", text) and not re.search(r"[A-Za-z]", text):
        raise ValueError("English explanation is in Kannada")

    article_ids: set[str] = set()
    amendment_ids: set[int] = set()
    section_ids: set[str] = set()
    date_pool: set[str] = set()
    named_amendments: set[str] = set()
    combined_quote = " ".join(normalize(source.excerpt) for source in sources)
    for source in sources:
        quote = normalize(source.excerpt)
        identity = normalize(source.provision)
        article_ids.update(ARTICLE.findall(quote))
        if source.document == "constitution-en" and re.match(r"^\d", identity):
            article_ids.add(identity)
            article_ids.add(identity.split("(")[0])
        amendment_ids.update(int(next(n for n in m if n)) for m in AMENDMENT.findall(quote))
        if source.amendment is not None:
            amendment_ids.add(source.amendment)
        section_ids.update(SECTION.findall(f"{identity} {quote}"))
        date_pool.update(DATE.findall(quote))
        if source.effective_date:
            date_pool.add(source.effective_date)
        named_amendments.update(NAMED_AMENDMENT.findall(quote))

    if not set(ARTICLE.findall(prose)) <= article_ids:
        raise ValueError("article identifier outside supplied evidence")
    if not {int(next(n for n in m if n)) for m in AMENDMENT.findall(prose)} <= amendment_ids:
        raise ValueError("amendment identifier outside supplied evidence")
    if not set(SECTION.findall(prose)) <= section_ids:
        raise ValueError("section identifier outside supplied evidence")
    if not set(DATE.findall(prose)) <= date_pool:
        raise ValueError("date outside supplied evidence")
    if not set(NAMED_AMENDMENT.findall(prose)) <= named_amendments:
        raise ValueError("named amendment outside supplied evidence")
    if not set(FOUR_DIGIT_YEAR.findall(DATE.sub("", prose))) <= _allowed_years(sources, headings):
        raise ValueError("year outside supplied evidence")
    if UNGROUNDED_RULING.search(prose) and not UNGROUNDED_RULING.search(combined_quote):
        raise ValueError("ungrounded court ruling or outcome guarantee")
    if (
        set(UNGROUNDED_COMMENCEMENT.findall(prose)) - set(UNGROUNDED_COMMENCEMENT.findall(combined_quote))
        and not any(source.effective_date for source in sources)
    ):
        raise ValueError("ungrounded commencement or judgment claim")


def validate_conversational_claim(claim, source, language: str, headings=None) -> str:
    """Validate a Groq conversational claim against its cited verified source; return exact excerpt."""
    exact_excerpt = resolve_verbatim_excerpt(claim.excerpt, source.excerpt)
    if exact_excerpt is None:
        raise ValueError("quotation not found verbatim in cited source")
    _check_conversational_prose(claim.text, (source,), language, headings)
    qualified = (source.kind in {"proviso", "explanation"} or QUALIFICATION.search(normalize(exact_excerpt)))
    if qualified and not CONVERSATIONAL_CONDITION[language].search(normalize(claim.text)):
        raise ValueError("qualification missing from explanation")
    return exact_excerpt


def validate_conversational_summary(summary_text: str, sources, language: str, headings=None) -> None:
    """Validate conversational summary prose against the cited verified sources."""
    if not sources:
        raise ValueError("summary requires cited sources")
    _check_conversational_prose(summary_text, sources, language, headings)
