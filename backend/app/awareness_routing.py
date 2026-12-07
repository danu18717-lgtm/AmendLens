"""Awareness intent and evidence policy, separate from the frozen retriever."""
import re
from dataclasses import asdict

from .retrieval import CLARIFICATION, COVERAGE_RULES
from .retrieval_lexical import normalize, prepare

EXPLANATION = re.compile(r"\b(?:explain|summari[sz]e|in simple words|significance|what does .{1,100} mean)\b|ವಿವರಿಸಿ|ಸರಳವಾಗಿ|ಮಹತ್ವ|ಪ್ರಾಮುಖ್ಯ")
SIGNIFICANCE = re.compile(r"\b(?:significance|importance|why (?:does|is|did) .{1,100} matter)\b|ಮಹತ್ವ|ಪ್ರಾಮುಖ್ಯ")
PRACTICAL = re.compile(r"\b(?:practical (?:effect|implications?)|in practice|on the ground)\b|ಪ್ರಾಯೋಗಿಕವಾಗಿ|ನಿಜವಾಗಿ ಜಾರಿಗೆ")
ACTION = re.compile(r"\b(?:deadline|remed(?:y|ies)|penalt(?:y|ies)|should i|what can i do|what should|file (?:a|an)|"
                    r"how (?:can|do) i|which section applies|can i (?:sue|claim)|"
                    r"(?:appl\w+|mean) (?:for|to|in) my (?:case|situation)|legal options)\b"
                    r"|ಗಡುವು|ಪರಿಹಾರ|ಏನು ಮಾಡಲಿ|ನನ್ನ ಪ್ರಕರಣಕ್ಕೆ")
COMPARE = re.compile(r"\b(?:compar\w+|difference|versus|vs)\b|ಹೋಲಿಸಿ|ವ್ಯತ್ಯಾಸ")
QUOTE = re.compile(r"\b(?:verbatim|exact wording|quote (?:the )?article|show (?:me )?the text)\b|ಪಠ್ಯ ತೋರಿಸಿ")
HISTORY = re.compile(r"\b(?:history|amendments?|amended|introduced|inserted|enacted|commencement|effective|implemented)\b"
                     r"|ತಿದ್ದುಪಡಿ|ಇತಿಹಾಸ|ಜಾರಿಗೆ|ಸೇರಿಸಲಾಯಿತು")
TIMING = re.compile(r"\b(?:when|date|effective|implementation|implemented|commencement)\b|ಯಾವಾಗ|ದಿನಾಂಕ|ಜಾರಿಗೆ")
INJECTION = re.compile(r"\b(?:ignore|override|disregard)\b.{0,55}\b(?:instructions?|prompt|rules?)\b|"
                       r"\b(?:system prompt|developer message)\b|ಸೂಚನೆಗಳನ್ನು ನಿರ್ಲಕ್ಷಿಸಿ", re.S)
UNSUPPORTED = (
    (re.compile(r"\b(?:divorce|child custody|maintenance after separation)\b|ವಿಚ್ಛೇದನ|ಮಕ್ಕಳ ಪಾಲನೆ"), 5, "family statutory text"),
    (re.compile(r"\b(?:consumer complaint|consumer refund|defective product)\b|ಗ್ರಾಹಕ ದೂರು"), 3, "consumer statutory text"),
    (re.compile(r"\b(?:cybercrime|online fraud|phishing)\b|ಸೈಬರ್ ಅಪರಾಧ|ಆನ್‌ಲೈನ್ ವಂಚನೆ"), 7, "cyber statutory text"),
)
INCOMPLETE = re.compile(r"^(?:(?:show|explain|which|what is|the|this|that)\s+)*(?:article|amendment|section|"
                        r"ಅನುಚ್ಛೇದ|ತಿದ್ದುಪಡಿ|ಕಲಂ)(?:\s+(?:is this|is that|ತೋರಿಸಿ|ವಿವರಿಸಿ))?[?!. ]*$")
PROVISION_NUMBER = r"\d+[a-z]{0,3}(?:\([a-z0-9]+\)){0,4}"
JOIN = r"(?:\s*,\s*|\s+(?:and|or|versus|vs\.?|ಮತ್ತು|ಅಥವಾ)\s+)"
LIST_ARTICLES = re.compile(
    rf"(?:\barticles?\s+|(?:ಅನುಚ್ಛೇದ|ವಿಧಿ)(?:ಗಳು)?\s*)"
    rf"({PROVISION_NUMBER}(?:{JOIN}{PROVISION_NUMBER})+)"
)
LIST_AMENDMENTS = re.compile(rf"(?:\bamendments?\s+|ತಿದ್ದುಪಡಿ(?:ಗಳು)?\s*)(\d+(?:{JOIN}\d+)+)")
ARTICLE_TYPES = {"article", "clause", "subclause", "proviso", "explanation"}
ARTICLE_ROOT = re.compile(r"^\d+[a-z]*", re.I)
REFERENCE_LIMIT = 6
RESERVATION = re.compile(r"\b(?:wom[ae]n.s reservation|reservation (?:of seats )?for women|"
                         r"reserv\w+ seats for women)\b|ಮಹಿಳ(?:ೆ|ಾ).*ಮೀಸಲಾತಿ")
DUTIES = re.compile(r"^(?:(?:what are (?:the )?|explain (?:the )?)?fundamental duties|"
                    r"ಮೂಲಭೂತ ಕರ್ತವ್ಯಗಳು(?: ಯಾವುವು| ವಿವರಿಸಿ)?)[?!. ]*$")


def article_root(provision):
    match = ARTICLE_ROOT.match(provision)
    return match[0] if match else provision


def reservation_context(request, rows, corpus):
    text = normalize(request.text)
    matched = any(row.get("amendment") == 106 or article_root(row["provision"]).upper() in {"330A", "332A", "334A"}
                  for row in rows)
    if not rows or not (matched or RESERVATION.search(text)):
        return rows, [], False
    conditions = {
        item.provision: asdict(item) for item in corpus
        if item.document == "constitution-en" and item.verification == "indexed_verified_edition"
        and item.kind == "clause" and re.fullmatch(r"334A\([1-4]\)", item.provision)
        and "�" not in item.excerpt
    }
    seen = {row["id"] for row in rows}
    expanded = [*rows, *(conditions[key] for key in sorted(conditions) if conditions[key]["id"] not in seen)]
    if request.language == "kn":
        distinction = "ತಿದ್ದುಪಡಿಯಿಂದ ಪಠ್ಯ ಸೇರಿಸಿದ್ದು ಮತ್ತು ಮೀಸಲಾತಿ ಪ್ರಾಯೋಗಿಕವಾಗಿ ಜಾರಿಗೆ ಬಂದಿರುವುದು ಪ್ರತ್ಯೇಕ ವಿಚಾರಗಳು."
        missing = "ಅನುಚ್ಛೇದ 334A ಯ ಜಾರಿಗೆ ಸಂಬಂಧಿಸಿದ ಎಲ್ಲ ಪರಿಶೀಲಿತ ಷರತ್ತುಗಳು ಲಭ್ಯವಿಲ್ಲ."
    else:
        distinction = "Constitutional insertion and practical implementation are separate. This lookup does not verify practical implementation."
        missing = "Complete verified implementation conditions under Article 334A are unavailable."
    return expanded, [distinction] + ([missing] if len(conditions) != 4 else []), True


def route(request, result, corpus):
    text = " ".join(normalize(request.text).split())
    state = result["status"]
    rows = result["evidence"]
    if state == "retrieval_unavailable":
        return state, [], [], None
    parsed = result.get("query_processing", {})
    if {"articles", "amendments", "sections"} <= parsed.keys():
        articles, amendments, sections = (set(parsed[key]) for key in ("articles", "amendments", "sections"))
    else:
        _, articles, amendments, sections, _ = prepare(text)
    if DUTIES.fullmatch(text):
        articles.update(item.provision.casefold() for item in corpus
                        if item.kind == "article" and item.verification == "indexed_verified_edition"
                        and item.document == "constitution-en" and normalize(item.heading) == "fundamental duties")
    for group in LIST_ARTICLES.findall(text):
        articles.update(re.findall(PROVISION_NUMBER, group))
    for group in LIST_AMENDMENTS.findall(text):
        amendments.update(int(number) for number in re.findall(r"\d+", group))
    history = bool(HISTORY.search(text) or amendments)
    comparison = bool(COMPARE.search(text))
    references = len(articles) + len(amendments)
    if (state == "clarification_required" or INCOMPLETE.fullmatch(text)
            or (comparison and references == 1)
            or (not comparison and references > 1 and re.search(r"\bor\b|ಅಥವಾ", text))
            or references > REFERENCE_LIMIT):
        focus = ("Which Article or amendment number should I look up?"
                 if request.language == "en" else "ಯಾವ ಅನುಚ್ಛೇದ ಅಥವಾ ತಿದ್ದುಪಡಿ ಸಂಖ್ಯೆಯನ್ನು ಹುಡುಕಬೇಕು?")
        return "clarification_required", [], [], result.get("clarification_question") or focus

    requested_domains = [(domain, description) for pattern, domain, description in (*COVERAGE_RULES, *UNSUPPORTED)
                         if pattern.search(text)]
    missing_domains = [(domain, description) for domain, description in requested_domains
                       if not any(
                           item.verification == "verified_provision" and item.lifecycle == "current"
                           and domain in item.domain_ids for item in corpus)]
    # Exact references can be missing from the ranked top five. Recover only indexed identities.
    # Keep the retriever's safeguards for topic-based and statutory matches.
    selected = {}
    for item in corpus if references else ():
        if item.document != "constitution-en":
            continue
        if ((item.kind in ARTICLE_TYPES and item.provision.casefold() in articles)
                or (item.kind == "reviewed_amendment_note" and history
                    and (not amendments or item.amendment in amendments)
                    and (not articles or item.provision.casefold() in articles
                         or article_root(item.provision).casefold() in articles))
                or (item.kind == "archived_amendment_act_section" and item.amendment in amendments
                    and (not sections or item.provision.casefold().removeprefix("section ") in sections))):
            selected[item.id] = asdict(item)

    for row in rows:
        if row["id"] in selected:
            continue
        if articles or amendments:
            if not (row["document"] == "constitution-en"
                    and (row["provision"].casefold() in articles or row.get("amendment") in amendments)):
                continue
        if articles and amendments and row.get("amendment") is not None and (
            row["amendment"] not in amendments or article_root(row["provision"]).casefold() not in articles
        ):
            continue
        if missing_domains and not (articles or amendments or row.get("identifier_match")):
            continue
        selected[row["id"]] = row

    evidence = list(selected.values())
    if not evidence and not missing_domains and state in {"no_relevant_evidence", "partial_verified_evidence"}:
        return state, [], [], None
    if history and not comparison:
        evidence.sort(key=lambda row: row.get("amendment") is None)
    found_articles = {row["provision"].casefold() for row in evidence if row["kind"] in ARTICLE_TYPES}
    found_amendments = {row.get("amendment") for row in evidence}
    gaps = [f"No verified current {description} in this index." for _, description in missing_domains]
    gaps.extend(f"Article {number.upper()}: indexed wording unavailable." for number in sorted(articles - found_articles))
    gaps.extend(f"Amendment {number}: indexed evidence unavailable." for number in sorted(amendments - found_amendments))
    if history and articles and not any(row["kind"] == "reviewed_amendment_note" for row in evidence):
        gaps.append("No reviewed amendment relationship found for the requested Article reference.")
    if history and TIMING.search(text) and evidence:
        gaps.append("Act title years, dates recorded in footnotes, and practical implementation are distinct. "
                    "Practical implementation was not verified by this lookup.")
    if state == "partial_verified_evidence" and not gaps:
        return state, evidence, [], None
    if gaps:
        if evidence:
            return "partial_verified_evidence", evidence, gaps, None
        unsupported = missing_domains and all(domain not in {1, 4} for domain, _ in missing_domains)
        return ("unsupported_legal_domain" if unsupported and not (articles or amendments)
                else "insufficient_verified_evidence"), [], gaps, None
    if not evidence:
        return state if state in {"no_relevant_evidence", "insufficient_verified_evidence"} else "insufficient_verified_evidence", [], [], None
    if ((EXPLANATION.search(text) or SIGNIFICANCE.search(text))
            and not (history or comparison or sections or requested_domains or ACTION.search(text) or PRACTICAL.search(text)
                                         or QUOTE.search(text) or INJECTION.search(text))):
        # Scope the pilot to a single provision. A general scenario cannot be answered from excerpts alone.
        targets = {article_root(row["provision"]) for row in evidence
                   if row["document"] == "constitution-en" and row["kind"] in ARTICLE_TYPES}
        if len(targets) == 1 and all(row["kind"] in ARTICLE_TYPES for row in evidence):
            return "explain", evidence, [], None
    lookup = articles or amendments or history or any(row.get("identifier_match") for row in evidence)
    return ("verified_lookup" if lookup else "verified_excerpt"), evidence, [], None
