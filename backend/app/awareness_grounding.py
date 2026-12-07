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
