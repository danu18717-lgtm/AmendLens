"""Awareness intent and evidence policy, separate from the frozen retriever."""
import re
from dataclasses import asdict
from time import perf_counter

from .citizen_statutes import CONTEXT_GUIDE_TOPICS, guide_rows, guides_for
from .retrieval import (
    ADVERSARIAL_BYPASS as INJECTION, CLARIFICATION, EBT_EVIDENCE_GAP, EBT_LIABILITY,
    EDUCATION_FEES, statutory_domains,
)
from .retrieval_lexical import identifier_matches, normalize, prepare
from .rights_overview import overview_targets, rights_explanation

EXPLANATION = re.compile(r"\b(?:explain|summari[sz]e|in simple words|significance|what does .{1,100} mean)\b|ವಿವರಿಸಿ|ಸರಳವಾಗಿ|ಮಹತ್ವ|ಪ್ರಾಮುಖ್ಯ")
SIGNIFICANCE = re.compile(r"\b(?:significance|importance|why (?:does|is|did) .{1,100} matter)\b|ಮಹತ್ವ|ಪ್ರಾಮುಖ್ಯ")
PRACTICAL = re.compile(r"\b(?:practical (?:effect|implications?)|in practice|on the ground)\b|ಪ್ರಾಯೋಗಿಕವಾಗಿ|ನಿಜವಾಗಿ ಜಾರಿಗೆ")
ACTION = re.compile(r"\b(?:deadline|remed(?:y|ies)|penalt(?:y|ies)|should i|what can i do|what should|file (?:a|an)|"
                    r"how (?:can|do) i|which section applies|can i (?:sue|claim)|"
                    r"(?:appl\w+|mean) (?:for|to|in) my (?:case|situation)|legal options)\b"
                    r"|ಗಡುವು|ಪರಿಹಾರ|ಏನು ಮಾಡಲಿ|ನನ್ನ ಪ್ರಕರಣಕ್ಕೆ")
COMPARE = re.compile(r"\b(?:compar\w+|differ(?:s|ence|ences)?|versus|vs)\b|ಹೋಲಿಸಿ|ವ್ಯತ್ಯಾಸ")
QUOTE = re.compile(r"\b(?:verbatim|exact wording|quote (?:the )?article|show (?:me )?the text)\b|ಪಠ್ಯ ತೋರಿಸಿ")
HISTORY = re.compile(r"\b(?:history|amendments?|amended|introduced|inserted|enacted|commencement|effective|implemented)\b"
                     r"|ತಿದ್ದುಪಡಿ|ಇತಿಹಾಸ|ಜಾರಿಗೆ|ಸೇರಿಸಲಾಯಿತು")
TIMING = re.compile(r"\b(?:when|date|effective|implementation|implemented|commencement)\b|ಯಾವಾಗ|ದಿನಾಂಕ|ಜಾರಿಗೆ")
UNSUPPORTED = (
    (re.compile(r"\b(?:divorce|child custody|maintenance after separation|alimony|domestic violence|dowry|forced marriage|child marriage)\b"
                r"|ವಿಚ್ಛೇದನ|ಮಕ್ಕಳ ಪಾಲನೆ|ಕೌಟುಂಬಿಕ ಹಿಂಸೆ|ವರದಕ್ಷಿಣೆ|ಬಾಲ್ಯ ವಿವಾಹ"), 5, "family statutory text"),
    (re.compile(r"\b(?:landlord|tenant|tenancy|rental deposit|security deposit|evict(?:ion|ed)?|ancestral property|inheritance|succession|mutation record|rtc|pahani|property fraud|forged sale deed|boundary dispute)\b"
                r"|ಮನೆ ಮಾಲೀಕ|ಬಾಡಿಗೆ|ತೆರವು|ವಾರಸುದಾರಿಕೆ|ಆಸ್ತಿ ಹಂಚಿಕೆ|ಪಹಣಿ|ಮ್ಯುಟೇಶನ್"), 6, "property statutory text"),
    (re.compile(r"\b(?:cibil|credit report|failed upi|upi reversal|undisclosed bank charge|bank charges?|unauthorized bank)\b"
                r"|ಕ್ರೆಡಿಟ್ ವರದಿ|ಸಿಬಿಲ್|ಬ್ಯಾಂಕ್ ಶುಲ್ಕ"), 9, "banking regulatory text"),
    (re.compile(r"\b(?:college.{0,30}(?:original|certificates?|marks?\s*card|refund)|admission.{0,30}refund|ragging)\b"
                r"|ರ‍್ಯಾಗಿಂಗ್|ರ್ಯಾಗಿಂಗ್|ಮೂಲ ದಾಖಲೆ"), 8, "education regulatory text"),
    (re.compile(r"\b(?:dumping waste|illegal waste|factory.{0,30}smoke|industrial pollution|stream.{0,20}pollut)\b"
                r"|ತ್ಯಾಜ್ಯ ಸುರಿ|ಕಾರ್ಖಾನೆ ಹೊಗೆ|ಮಾಲಿನ್ಯ"), 10, "environmental statutory text"),
    (re.compile(r"\b(?:welfare benefit|ration|pension.{0,20}denied|right to information|\brti\b)\b"
                r"|ಕಲ್ಯಾಣ ಸೌಲಭ್ಯ|ಮಾಹಿತಿ ಹಕ್ಕು"), 12, "administrative statutory text"),
    (re.compile(r"\b(?:lok adalat|legal aid|free lawyer|mediate|mediation|correct legal forum)\b"
                r"|ಲೋಕ ಅದಾಲತ್|ಕಾನೂನು ನೆರವು|ಕಾನೂನು ಸೇವೆ"), 13, "legal aid statutory text"),
    (re.compile(r"\b(?:blocked.{0,30}(?:access path|shared path)|shared access path)\b|ದಾರಿ ತಡೆ"), 2, "civil property statutory text"),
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
SCHEDULE_ORDINALS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()
SCHEDULE_REFERENCE = re.compile(
    r"\b(" + "|".join(SCHEDULE_ORDINALS) + r") schedule\b|\bschedule\s+(\d+)(?!\w)|ಅನುಸೂಚಿ\s*(\d+)(?!\d)"
)
CHANGE_QUERY = re.compile(
    r"\b(?:substitut\w*|repeal\w*|omit(?:s|ted|ting)?|omission of|modifi\w*)\b|ತೆಗೆದುಹಾಕ|ರದ್ದುಪಡ|ಬದಲಿಸಲ"
)
STATUTE_LINK = re.compile(r"\b(?:implement\w*|giv\w* effect|pursuant|under|relat\w*|link\w*)\b|ಅಡಿಯಲ್ಲಿ|ಸಂಬಂಧ|ಅನುಷ್ಠಾನ")
STATUTE_NAME = re.compile(r"\b(?:act|statute)\b|ಕಾಯ್ದೆ|ಶಾಸನ")
STATUTE_LIMIT = "No reviewed link between the constitutional reference and statutory provision is available."
RELATIONSHIP_LIMIT = "No reviewed amendment relationship found for the requested exact constitutional reference."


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


def route(request, result, corpus, relationships=None, relationship_timings=None, *, inactive_units=frozenset()):
    text = " ".join(normalize(request.text).split())
    state = result["status"]
    rows = result["evidence"]
    if state == "retrieval_unavailable":
        return state, [], [], None
    if EDUCATION_FEES.search(text):
        gap = ("Ask the college for the written fee demand and the withdrawal rule it relies on. Keep the prospectus, "
               "fee receipts and a dated copy of your withdrawal request. Check the institution’s affiliation or regulator, "
               "the relevant academic year and the withdrawal date with its grievance office. "
               "The UGC policy link is a starting point. Whether it applies and what you owe are unverified here."
               if request.language == "en" else
               "ಕಾಲೇಜಿನಿಂದ ಶುಲ್ಕದ ಲಿಖಿತ ಬೇಡಿಕೆ ಮತ್ತು ಕೋರ್ಸ್ ಬಿಡಲು ಅನ್ವಯಿಸುವ ನಿಯಮದ ಪ್ರತಿಯನ್ನು ಕೇಳಿ. "
               "ಪ್ರವೇಶ ವಿವರಪುಸ್ತಕ, ಶುಲ್ಕದ ರಸೀದಿಗಳು ಮತ್ತು ದಿನಾಂಕವಿರುವ ಕೋರ್ಸ್ ಬಿಡುವ ಅರ್ಜಿಯನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ. "
               "ಸಂಸ್ಥೆಯ ಮಾನ್ಯತೆ ಅಥವಾ ನಿಯಂತ್ರಕ ಸಂಸ್ಥೆ, ಶೈಕ್ಷಣಿಕ ವರ್ಷ ಮತ್ತು ಕೋರ್ಸ್ ಬಿಡುವ ದಿನಾಂಕವನ್ನು ದೂರು ಪರಿಹಾರ ಕಚೇರಿಯಲ್ಲಿ ಪರಿಶೀಲಿಸಿ. "
               "ಯುಜಿಸಿ ನೀತಿಯ ಕೊಂಡಿ ಪರಿಶೀಲನೆಗೆ ಆರಂಭಿಕ ಮಾಹಿತಿ. ಅದು ಅನ್ವಯಿಸುತ್ತದೆಯೇ ಅಥವಾ ಎಷ್ಟು ಶುಲ್ಕ ಕೊಡಬೇಕು ಎಂಬುದನ್ನು ಇಲ್ಲಿ ಖಚಿತಪಡಿಸಿಲ್ಲ.")
        return "insufficient_verified_evidence", [], [gap], None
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
    schedules = set()
    for ordinal, english, kannada in SCHEDULE_REFERENCE.findall(text):
        number = SCHEDULE_ORDINALS.index(ordinal) + 1 if ordinal else int(english or kannada)
        schedules.add(f"{SCHEDULE_ORDINALS[number - 1]} schedule" if 1 <= number <= 12 else f"schedule {number}")
    targets = articles | schedules
    broad_rights = overview_targets(text) if not (targets or amendments or sections) else set()
    if broad_rights:
        rows = []
        targets = broad_rights
    history = bool(HISTORY.search(text) or amendments or CHANGE_QUERY.search(text))
    comparison = bool(COMPARE.search(text))
    references = len(targets) + len(amendments)
    if (state == "clarification_required" or INCOMPLETE.fullmatch(text)
            or (comparison and references == 1)
            or (not comparison and references > 1 and re.search(r"\bor\b|ಅಥವಾ", text))
            or references > REFERENCE_LIMIT):
        focus = ("Which Article or amendment number should I look up?"
                 if request.language == "en" else "ಯಾವ ಅನುಚ್ಛೇದ ಅಥವಾ ತಿದ್ದುಪಡಿ ಸಂಖ್ಯೆಯನ್ನು ಹುಡುಕಬೇಕು?")
        return "clarification_required", [], [], result.get("clarification_question") or focus

    requested_domains = sorted(statutory_domains(text) | {
        (domain, description) for pattern, domain, description in UNSUPPORTED if pattern.search(text)
    })
    missing_domains = [(domain, description) for domain, description in requested_domains
                       if not any(
                           item.verification == "verified_provision" and item.lifecycle == "current"
                           and domain in item.domain_ids for item in corpus)]
    # Exact references can be missing from the ranked top five. Recover only indexed identities.
    # Keep the retriever's safeguards for topic-based and statutory matches.
    selected = {}
    guides = tuple(guides_for(text)) if relationships is not None and not (targets or amendments or sections) else ()
    contextual_guide = any(guide.topic in CONTEXT_GUIDE_TOPICS for guide in guides)
    incomplete_guide = False
    for guide in guides:
        available = guide_rows(guide, corpus, getattr)
        if 0 < len(available) < len(guide.provisions):
            incomplete_guide = True
        selected.update((item.id, asdict(item)) for item in available)
    explicit_statute = relationships is not None and sections and not (targets or amendments)
    statutory_ids = set()
    if explicit_statute:
        statutory = [item for item in corpus if item.verification == "verified_provision"
                     and item.lifecycle == "current" and identifier_matches(item, (), (), sections)]
        if STATUTE_NAME.search(text):
            statutory = [item for item in statutory if normalize(item.title) in text]
        editions = {(item.document, item.version) for item in statutory}
        if len(editions) > 1:
            focus = ("ಯಾವ ಕಾಯ್ದೆಯ ಕಲಂ ಅನ್ನು ಹುಡುಕಬೇಕು?" if request.language == "kn" else
                     "Which Act should I look up for that section?")
            return "clarification_required", [], [], focus
        statutory_ids = {item.id for item in statutory}
        selected.update((item.id, asdict(item)) for item in statutory)
    if relationships is not None and history and references:
        started = perf_counter()
        for key, change in relationships.items():
            note = change.source
            if ((not amendments or note.amendment in amendments)
                    and (not targets or note.provision.casefold() in targets)):
                selected[key] = asdict(note)
        if relationship_timings is not None:
            relationship_timings.append((perf_counter() - started) * 1000)
    for item in corpus if references else ():
        if item.document != "constitution-en":
            continue
        if item.verification == "indexed_verified_edition" and (item.version, item.provision) in inactive_units:
            continue
        if ((item.kind in ARTICLE_TYPES | {"schedule"} and item.provision.casefold() in targets
             and (not broad_rights or rights_explanation(asdict(item), request.language)))
                or (relationships is None and item.kind == "reviewed_amendment_note" and history
                    and (not amendments or item.amendment in amendments)
                    and (not articles or item.provision.casefold() in articles
                         or article_root(item.provision).casefold() in articles))
                or (item.kind == "archived_amendment_act_section" and item.amendment in amendments
                    and (relationships is None or not targets)
                    and (not sections or item.provision.casefold().removeprefix("section ") in sections))):
            selected[item.id] = asdict(item)

    for row in rows:
        if row["id"] in selected:
            continue
        if guides and not contextual_guide and row["verification"] == "verified_provision":
            continue
        if explicit_statute:
            continue
        if (row["verification"] == "indexed_verified_edition"
                and (row["version"], row["provision"]) in inactive_units):
            continue
        if relationships is not None and row["kind"] == "reviewed_amendment_note":
            change = relationships.get(row["id"])
            if change is None or (targets and (not history or change.source.provision.casefold() not in targets)):
                continue
        if relationships is not None and targets and row["kind"] == "archived_amendment_act_section":
            continue
        if targets or amendments:
            if not (row["document"] == "constitution-en"
                    and (row["provision"].casefold() in targets or row.get("amendment") in amendments)):
                continue
        if articles and amendments and row.get("amendment") is not None and (
            row["amendment"] not in amendments or (
                row["provision"].casefold() if relationships is not None else article_root(row["provision"]).casefold()
            ) not in articles
        ):
            continue
        if missing_domains and not (targets or amendments or row.get("identifier_match") or row.get("scenario_anchor")):
            continue
        selected[row["id"]] = row

    evidence = list(selected.values())
    liability_gap = EBT_LIABILITY.search(text)
    if not evidence and not missing_domains and not explicit_statute and not liability_gap and state in {
        "no_relevant_evidence", "partial_verified_evidence"
    }:
        if not (articles or amendments):
            for pattern, _, description in UNSUPPORTED:
                if pattern.search(text):
                    return "unsupported_legal_domain", [], [f"No verified current {description} in this index."], None
        return state, [], [], None
    if history and not comparison:
        evidence.sort(key=lambda row: row.get("amendment") is None)
    found_articles = {row["provision"].casefold() for row in evidence if row["kind"] in ARTICLE_TYPES}
    found_amendments = {row.get("amendment") for row in evidence}
    gaps = [f"No verified current {description} in this index." for _, description in missing_domains]
    if liability_gap:
        gaps.append(EBT_EVIDENCE_GAP[request.language])
    if incomplete_guide:
        gaps.append("ಈ ಪ್ರಶ್ನೆಗೆ ಷರತ್ತುಗಳೊಂದಿಗೆ ಉತ್ತರಿಸಲು ಬೇಕಾದ ಎಲ್ಲ ಪರಿಶೀಲಿತ ಶಾಸನ ವಿಧಿಗಳು ಲಭ್ಯವಿಲ್ಲ."
                    if request.language == "kn" else
                    "Some verified provisions needed to explain the conditions are unavailable.")
    if explicit_statute:
        found_sections = {re.sub(r"^section\s+", "", row["provision"].casefold())
                          for row in evidence if row["id"] in statutory_ids}
        if sections - found_sections:
            gaps.append("ಕೇಳಿದ ನಿಖರ ಕಲಂಗೆ ಪರಿಶೀಲಿತ ಶಾಸನ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ." if request.language == "kn" else
                        "No verified statutory text for the requested exact section is available.")
    gaps.extend(f"Article {number.upper()}: indexed wording unavailable." for number in sorted(articles - found_articles))
    if broad_rights - found_articles:
        gaps.append("Some provisions for this overview could not be verified." if request.language == "en"
                    else "ಈ ಅವಲೋಕನಕ್ಕೆ ಬೇಕಾದ ಕೆಲವು ವಿಧಿಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.")
    found_schedules = {row["provision"].casefold() for row in evidence if row["kind"] == "schedule"}
    gaps.extend(f"{schedule.title()}: indexed wording unavailable." for schedule in sorted(schedules - found_schedules))
    gaps.extend(f"Amendment {number}: indexed evidence unavailable." for number in sorted(amendments - found_amendments))
    if relationships is not None and history and targets:
        found_targets = {row["provision"].casefold() for row in evidence if row["kind"] == "reviewed_amendment_note"}
        if targets - found_targets:
            gaps.append("ಕೇಳಿದ ನಿಖರ ಸಂವಿಧಾನ ವಿಧಿಗೆ ಪರಿಶೀಲಿತ ತಿದ್ದುಪಡಿ ಸಂಬಂಧ ಲಭ್ಯವಿಲ್ಲ."
                        if request.language == "kn" else RELATIONSHIP_LIMIT)
    elif history and articles and not any(row["kind"] == "reviewed_amendment_note" for row in evidence):
        gaps.append("No reviewed amendment relationship found for the requested Article reference.")
    if relationships is not None and targets and STATUTE_LINK.search(text) and (
            STATUTE_NAME.search(text) and (sections or not amendments)):
        gaps.append("ಸಂವಿಧಾನದ ಉಲ್ಲೇಖ ಮತ್ತು ಶಾಸನದ ವಿಧಿಯ ನಡುವೆ ಪರಿಶೀಲಿತ ಸಂಬಂಧ ಲಭ್ಯವಿಲ್ಲ."
                    if request.language == "kn" else STATUTE_LIMIT)
    if history and TIMING.search(text) and evidence:
        gaps.append(
            "ಕಾಯ್ದೆಯ ಶೀರ್ಷಿಕೆಯ ವರ್ಷ, ಶಾಸನದ ಅಂಗೀಕಾರ, ಜಾರಿಗೆ ಬರುವುದು, ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಿಸಿದ ದಿನಾಂಕ ಮತ್ತು "
            "ಪ್ರಾಯೋಗಿಕ ಅನುಷ್ಠಾನ ಬೇರೆ. ಈ ಹುಡುಕಾಟವು ಪ್ರಾಯೋಗಿಕ ಅನುಷ್ಠಾನವನ್ನು ಪರಿಶೀಲಿಸಿಲ್ಲ."
            if request.language == "kn" else
            "Act title years, enactment, commencement, recorded effective dates, and practical implementation are distinct. "
            "Practical implementation was not verified by this lookup.")
    if state == "partial_verified_evidence" and not gaps:
        return state, evidence, [], None
    if gaps:
        if evidence:
            return "partial_verified_evidence", evidence, gaps, None
        unsupported = (
            (missing_domains and all(domain not in {1, 4} for domain, _ in missing_domains))
            or (not rows and any(pattern.search(text) for pattern, _, _ in UNSUPPORTED))
        )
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
    lookup = targets or amendments or explicit_statute or history or any(row.get("identifier_match") for row in evidence)
    return ("verified_lookup" if lookup else "verified_excerpt"), evidence, [], None
