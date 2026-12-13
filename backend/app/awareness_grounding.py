"""Preliminary checks on claims and packet sufficiency. No entailment inference."""
from datetime import date as _date
import re

from .awareness_routing import COMPARE, INJECTION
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
LINK_RE = re.compile(
    r"\b[a-z][a-z0-9+.-]{1,20}\s*://|\bmailto:|\bwww\.|"
    r"\b[a-z0-9-]+\.(?:com|org|net|in|gov|edu|io|co|uk|info|biz|me|ai|app|dev|nic)\b",
    re.I,
)
UNGROUNDED_FIR = re.compile(
    r"\b(?:file|lodge|register)\s+(?:an?\s+)?fir\b|\bfirst information report\b|"
    r"ಎಫ್[‌\u200c]?ಐಆರ್\s*(?:ದಾಖಲಿಸ|ಮಾಡಿ|ಹಾಕಿ)|ಪೊಲೀಸರು.{0,30}ಎಫ್[‌\u200c]?ಐಆರ್",
    re.I,
)
SUBSECTION_OF_RE = re.compile(
    r"\b(?:sub-?section|clause)\s*\(([a-z0-9]+)\)\s*of\s*section\s*(\d+[a-z]*)\b",
    re.I,
)
LOCAL_SUBSECTION_RE = re.compile(r"(?:^|\s|\bsub-?section\s*)\(([a-z0-9]+)\)", re.I)
_MONTHS = {
    "en": "january february march april may june july august september october november december".split(),
    "kn": "ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್".split(),
}
KANNADA_DATE = re.compile(r"\b\d{1,2}\s+(?:" + "|".join(_MONTHS["kn"]) + r")\s+\d{4}(?!\d)")
OFFENCE_CLASSIFICATION = re.compile(
    r"(?:(?:hurt|grievous hurt|beat(?:ing|en)?|assault|rash driving|briber?y|cheating|"
    r"this (?:incident|offence|case|act|matter)|the (?:incident|offence)|114|115|116|281|318|"
    r"ಹಲ್ಲೆ|ಗಾಯ|ಗಂಭೀರ ಗಾಯ|ಹೊಡೆತ|ವಂಚನೆ|ಲಂಚ).{0,140}?"
    r"\b(?:is|are|falls? under|classified as|treated as|counts as|report(?:ed)?(?:\s+\w+){0,3}\s+as|"
    r"ಆಗಿರುತ್ತದೆ|ಎಂದು ಪರಿಗಣಿಸಲಾಗುತ್ತದೆ)\s+(?:a\s+)?(?:non-?)?cognizable\b|"
    r"\b(?:non-?)?cognizable\s+offence\b.{0,50}\b(?:such as|like|including|namely)\b.{0,50}"
    r"(?:hurt|grievous hurt|beat(?:ing|en)?|assault|rash driving|briber?y|cheating|114|115|116|281|318)|"
    r"\b(?:this|the|your|such)\s+(?:non-?)?cognizable\s+offence\b|"
    r"(?:ಸಂಜ್ಞಾತ್ಮಕ|ಸಂಜ್ಞೇಯ|ಅಸಂಜ್ಞೇಯ).{0,50}(?:ಹಲ್ಲೆ|ಗಾಯ|ಗಂಭೀರ ಗಾಯ|ಹೊಡೆತ|114|115|116)|"
    r"(?:ಹಲ್ಲೆ|ಗಾಯ|ಗಂಭೀರ ಗಾಯ|ಹೊಡೆತ|114|115|116).{0,50}(?:ಸಂಜ್ಞಾತ್ಮಕ|ಸಂಜ್ಞೇಯ|ಅಸಂಜ್ಞೇಯ))",
    re.I,
)
COGNIZABLE_TERM = re.compile(r"\bcognizable\b|ಸಂಜ್ಞಾತ್ಮಕ|ಸಂಜ್ಞೇಯ", re.I)
NON_COGNIZABLE_TERM = re.compile(r"\bnon[- ]?cognizable\b|ಅಸಂಜ್ಞೇಯ|ನಾನ್[- ]?ಕಾಗ್ನಿಸಬಲ್", re.I)
CLASSIFICATION_ASSERTION = re.compile(
    r"(?:\b(?:is|are|was|were|constitutes?|amounts to|classified as|treated as)\s+"
    r"(?:an?\s+)?(?:non[- ]?)?cognizable\b"
    r"|(?:non[- ]?cognizable|ಕಾಗ್ನಿಸಬಲ್|ಸಂಜ್ಞೇಯ|ಅಸಂಜ್ಞೇಯ)[^.!?।]{0,50}"
    r"(?:ಆಗಿರುವುದರಿಂದ|ಇರುವುದರಿಂದ|ಆಗಿದೆ|ಎಂದು ಪರಿಗಣಿಸಲಾಗುತ್ತದೆ))", re.I,
)
CONDITIONAL_CLASSIFICATION = re.compile(
    r"\b(?:if|whether|where)\b[^.!?;,:]{0,65}$|"
    r"(?:cognizable|ಕಾಗ್ನಿಸಬಲ್|ಸಂಜ್ಞೇಯ|ಅಸಂಜ್ಞೇಯ)[^.!?।]{0,30}(?:ಆಗಿದ್ದರೆ|ಇದ್ದರೆ|ಆದರೆ)$",
    re.I,
)
CLASSIFICATION_DEPENDS = re.compile(
    r"\b(?:depend\w*|injur\w*|circumstance\w*|facts?|applicable provisions?)\b|ಅವಲಂಬಿತ|ಗಾಯ|ಸಂದರ್ಭ|ಸಂಗತಿ|ವಿಧಿಗಳ",
    re.I,
)
PUNISHMENT_WORD = re.compile(
    r"\b(?:punish\w*|imprison\w*|jail|fine|penalt\w*|sentence)\b|ಶಿಕ್ಷೆ|ಜೈಲು|ದಂಡ", re.I
)
GRIEVOUS_PUNISHMENT = re.compile(
    r"(?:(?:grievous hurt|section\s*116|ಸೆಕ್ಷನ್\s*116|ಕಲಂ\s*116|ಗಂಭೀರ ಗಾಯ).{0,70}"
    r"(?:\b(?:punish\w*|imprison\w*|jail|fine|penalt\w*|sentence)\b|ಶಿಕ್ಷೆ|ಜೈಲು|ದಂಡ)|"
    r"(?:\b(?:punish\w*|imprison\w*|jail|fine|penalt\w*|sentence)\b|ಶಿಕ್ಷೆ|ಜೈಲು|ದಂಡ).{0,45}"
    r"(?:grievous hurt|section\s*116|ಸೆಕ್ಷನ್\s*116|ಕಲಂ\s*116|ಗಂಭೀರ ಗಾಯ))",
    re.I,
)
DIRECTIVE_CONTENT = re.compile(
    r"equal pay for equal work|maternity relief|just and humane conditions|ಸಮಾನ ವೇತನ|ಹೆರಿಗೆ ನೆರವ|ಮಾನವೀಯ ಕೆಲಸ", re.I
)
DIRECTIVE_LABEL = re.compile(r"\bdirective principles?\b|\bpart\s*iv\b|ನಿರ್ದೇಶಕ ತತ್ವ", re.I)
RIGHTS_LABEL = re.compile(r"\bfundamental rights?\b|\bpart\s*iii\b|ಮೂಲಭೂತ ಹಕ್ಕು", re.I)
ENFORCEABILITY = re.compile(r"enforceab|enforc\w*.{0,35}court|court.{0,35}enforc|ನ್ಯಾಯಾಲಯ.{0,35}ಜಾರಿಗೆ", re.I)
ABSOLUTE_CONCLUSION = re.compile(
    r"\b(?:always|automatically|in every case|without exception|regardless of|guaranteed)\b"
    r"|ಎಲ್ಲ ಸಂದರ್ಭಗಳಲ್ಲೂ|ವಿನಾಯಿತಿ ಇಲ್ಲದೆ|ಸ್ವಯಂಚಾಲಿತವಾಗಿ|ಖಚಿತವಾಗಿ"
)
MANDATORY_REMEDY = re.compile(
    r"\b(?:must|shall|will)\s+(?:grant|award|approve|order payment of|release|convict|arrest)\b"
    r"|ಕಡ್ಡಾಯವಾಗಿ.{0,25}(?:ಪರಿಹಾರ|ಆದೇಶ|ಬಂಧಿಸ)"
)
DISCRETIONARY = re.compile(r"\b(?:may|discretion|if satisfied)\b")
RIGHT_CONFLATION = re.compile(
    r"\b(?:fundamental rights?|constitutional right to equal|right to equal pay|right to just|"
    r"guarantees?.{0,35}(?:equal pay|maternity|just work))\b|ಮೂಲಭೂತ ಹಕ್ಕು|ಸಮಾನ ವೇತನ.*ಹಕ್ಕು",
    re.I,
)


CONVERSATIONAL_CONDITION = {
    "en": re.compile(
        r"\b(?:except|unless|without|only|provided|subject|condition\w*|not|nothing|cannot|prohibit\w*|"
        r"exclud\w*|limit\w*|depend\w*|determin\w*|after|save by|must|require\w*|if|when|manner)\b"
    ),
    "kn": re.compile(
        r"ಹೊರತಾಗಿ|ಹೊರತುಪಡಿಸಿ|ಹೊರತು|ವಿನಾ|ವಿನಾಯಿತಿ|ಲ್ಲದೆ|ಇಲ್ಲದಿದ್ದರೆ|ಇಲ್ಲ|ಬಾರದು|ಸಾಧ್ಯವಿಲ್ಲ|ತಪ್ಪಿದರೆ|ಕಡ್ಡಾಯ|"
        r"ಷರತ್ತು|ಅನ್ವಯ|ಅನುಸಾರ|ಮೂಲಕ|ಒಳಪಟ್ಟ|ಅಧೀನ|ಮಾತ್ರ|ನಂತರ|ನಿಷೇಧ|ಮಿತಿ|ಅಗತ್ಯ|ರೀತಿಯಲ್ಲಿ|ನಿರ್ಧರಿಸ|ಸಂದರ್ಭ|ನಿಯಮಗಳಿಗೆ|ಕಾನೂನಿನ ಪ್ರಕಾರ"
    ),
}
QUALIFICATION_CUE = {
    "en": re.compile(r"\b(?:if|unless|except|otherwise|provided|subject to|only|without|where|when|"
                     r"not|cannot|excluded?|exception|under these conditions|depending on)\b"),
    "kn": re.compile(r"ಆಗಿದ್ದರೆ|ಇದ್ದರೆ|ಆದರೆ|ಹೊರತು|ವಿನಾಯಿತಿ|ಲ್ಲದೆ|ಇಲ್ಲದಿದ್ದರೆ|ಇಲ್ಲ|ಬಾರದು|"
                     r"ಷರತ್ತು|ಒಳಪಟ್ಟ|ಅಧೀನ|ಮಾತ್ರ|ಅವಲಂಬ"),
}


def _constitutional_parts(sources):
    parts = set()
    for source in sources:
        if source.document == "constitution-en":
            match = re.match(r"^(\d+)", source.provision)
            if match and 12 <= int(match[1]) <= 35:
                parts.add(3)
            elif match and 36 <= int(match[1]) <= 51:
                parts.add(4)
    return parts


def comparison_has_evidence(text, sources):
    """Require evidence for every identifiable side before presenting a comparison."""
    text = normalize(text)
    if not COMPARE.search(text):
        return True
    if RIGHTS_LABEL.search(text) and DIRECTIVE_LABEL.search(text):
        return _constitutional_parts(sources) == {3, 4}
    articles = set(ARTICLE.findall(text))
    for match in re.finditer(
        r"(?:\barticles?|ಅನುಚ್ಛೇದಗಳು?)\s+(\d+[a-z]?)(?:\s*(?:,|and|&|vs\.?|versus|ಮತ್ತು)\s*(\d+[a-z]?))+",
        text,
    ):
        articles.update(re.findall(r"\b\d+[a-z]?\b", match.group(0)))
    sections = set(SECTION.findall(text))
    for match in re.finditer(
        r"(?:\bsections?|ಕಲಂಗಳು?|ಸೆಕ್ಷನ್ಗಳು?)\s+(\d+[a-z]?)(?:\s*(?:,|and|&|vs\.?|versus|ಮತ್ತು)\s*(\d+[a-z]?))+",
        text,
    ):
        sections.update(re.findall(r"\b\d+[a-z]?\b", match.group(0)))
    amendments = {int(next(n for n in m if n)) for m in AMENDMENT.findall(text)}
    if len(articles) + len(sections) + len(amendments) < 2:
        return False
    return (
        articles <= {normalize(s.provision) for s in sources if s.document == "constitution-en"}
        and sections <= {normalize(s.provision).removeprefix("section ") for s in sources}
        and amendments <= {s.amendment for s in sources}
    )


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
        years.update(FOUR_DIGIT_YEAR.findall(DATE.sub("", normalize(source.excerpt))))
    return years


def _check_conversational_prose(text: str, sources, language: str, headings=None, *, support_span=None) -> None:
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
        explicit_sections = set(SECTION.findall(f"{identity} {quote}"))
        section_ids.update(explicit_sections)
        for sub, sec in SUBSECTION_OF_RE.findall(quote):
            section_ids.add(f"{sec}({sub})")
        for base_sec in SECTION.findall(identity):
            for sub in LOCAL_SUBSECTION_RE.findall(quote):
                section_ids.add(f"{base_sec}({sub})")
        date_pool.update(DATE.findall(quote))
        date_pool.update(KANNADA_DATE.findall(quote))
        if source.effective_date:
            date_pool.add(source.effective_date)
            try:
                parsed_date = _date.fromisoformat(source.effective_date)
                for lang_key in ("en", "kn"):
                    date_pool.add(f"{parsed_date.day} {_MONTHS[lang_key][parsed_date.month - 1]} {parsed_date.year}")
            except ValueError:
                pass
        named_amendments.update(NAMED_AMENDMENT.findall(quote))

    if not set(ARTICLE.findall(prose)) <= article_ids:
        raise ValueError("article identifier outside supplied evidence")
    if not {int(next(n for n in m if n)) for m in AMENDMENT.findall(prose)} <= amendment_ids:
        raise ValueError("amendment identifier outside supplied evidence")
    if not set(SECTION.findall(prose)) <= section_ids:
        raise ValueError("section identifier outside supplied evidence")
    if not (set(DATE.findall(prose)) | set(KANNADA_DATE.findall(prose))) <= date_pool:
        raise ValueError("date outside supplied evidence")
    if not set(NAMED_AMENDMENT.findall(prose)) <= named_amendments:
        raise ValueError("named amendment outside supplied evidence")
    if not set(FOUR_DIGIT_YEAR.findall(KANNADA_DATE.sub("", DATE.sub("", prose)))) <= _allowed_years(sources, headings):
        raise ValueError("year outside supplied evidence")
    source_quotes = [normalize(source.excerpt) for source in sources]
    support = normalize(support_span) if support_span is not None else " ".join(source_quotes)
    for sentence in re.split(r"[.!?।;]+", prose):
        for assertion in CLASSIFICATION_ASSERTION.finditer(sentence):
            if CONDITIONAL_CLASSIFICATION.search(sentence[:assertion.start()]):
                continue
            if sentence.strip() not in support:
                raise ValueError("procedural wording does not establish the offence classification")
    if ABSOLUTE_CONCLUSION.search(prose) and not all(
        match.group() in support for match in ABSOLUTE_CONCLUSION.finditer(prose)
    ):
        raise ValueError("categorical conclusion outside supplied text")
    if DISCRETIONARY.search(support) and MANDATORY_REMEDY.search(prose) and not MANDATORY_REMEDY.search(support):
        raise ValueError("discretionary power stated as a mandatory outcome")
    if DIRECTIVE_LABEL.search(prose):
        if 4 not in _constitutional_parts(sources):
            raise ValueError("directive principles claimed without Part IV evidence")
        if ENFORCEABILITY.search(prose) and not any(
            s.document == "constitution-en" and normalize(s.provision).split("(")[0] == "37"
            for s in sources
        ):
            raise ValueError("enforceability comparison requires Article 37")
    if UNGROUNDED_RULING.search(prose) and not any(UNGROUNDED_RULING.search(q) for q in source_quotes):
        raise ValueError("ungrounded court ruling or outcome guarantee")
    if (
        set(UNGROUNDED_COMMENCEMENT.findall(prose)) - {w for q in source_quotes for w in UNGROUNDED_COMMENCEMENT.findall(q)}
        and not any(source.effective_date for source in sources)
    ):
        raise ValueError("ungrounded commencement or judgment claim")
    if OFFENCE_CLASSIFICATION.search(prose) and not any(OFFENCE_CLASSIFICATION.search(q) for q in source_quotes):
        raise ValueError("unsupported offence classification")
    if (len(sources) > 1
            and any(s.provision == "Section 173" for s in sources)
            and any(s.provision == "Section 174" for s in sources)):
        if COGNIZABLE_TERM.search(prose) and not NON_COGNIZABLE_TERM.search(prose):
            raise ValueError("cognizable summary must also explain non-cognizable procedure")
        if COGNIZABLE_TERM.search(prose) and not CLASSIFICATION_DEPENDS.search(prose):
            raise ValueError("summary must state classification depends on injuries and circumstances")
    if all(source.provision in {"Section 114", "Section 116"} for source in sources) and PUNISHMENT_WORD.search(prose):
        raise ValueError("unsupported punishment claim for non-punishment section")
    if GRIEVOUS_PUNISHMENT.search(prose) and not any(GRIEVOUS_PUNISHMENT.search(q) for q in source_quotes):
        raise ValueError("unsupported grievous hurt punishment claim")
    if UNGROUNDED_FIR.search(prose):
        has_fir_support = any(
            re.search(r"\b(?:fir|first information)\b", q)
            or (COGNIZABLE_TERM.search(q) and not NON_COGNIZABLE_TERM.search(q))
            for q in source_quotes
        )
        if not has_fir_support:
            raise ValueError("ungrounded FIR registration claim")
    has_dpsp_source = any(
        source.document == "constitution-en" and source.provision in {"39(d)", "42"} for source in sources
    )
    if has_dpsp_source and DIRECTIVE_CONTENT.search(prose):
        if not DIRECTIVE_LABEL.search(prose) or RIGHT_CONFLATION.search(prose):
            raise ValueError("directive principle must be distinguished from fundamental rights")


def validate_conversational_claim(claim, source, language: str, headings=None) -> str:
    """Validate a Groq conversational claim against its cited verified source; return exact excerpt."""
    exact_excerpt = resolve_verbatim_excerpt(claim.excerpt, source.excerpt)
    if exact_excerpt is None:
        raise ValueError("quotation not found verbatim in cited source")
    _check_conversational_prose(claim.text, (source,), language, headings, support_span=exact_excerpt)
    start = source.excerpt.find(exact_excerpt)
    after_quote = source.excerpt[start + len(exact_excerpt):]
    immediately_qualified = re.match(r"^[\s:;,.\u2014]*(?:provided(?: further| also)? that|unless|except|subject to)\b",
                                     normalize(after_quote))
    qualified = (source.kind in {"proviso", "explanation"} or immediately_qualified
                 or QUALIFICATION.search(normalize(exact_excerpt)))
    if qualified and not QUALIFICATION_CUE[language].search(normalize(claim.text)):
        raise ValueError("qualification missing from explanation")
    return exact_excerpt


def validate_conversational_summary(summary_text: str, sources, language: str, headings=None) -> None:
    """Validate conversational summary prose against the cited verified sources."""
    if not sources:
        raise ValueError("summary requires cited sources")
    _check_conversational_prose(summary_text, sources, language, headings)
