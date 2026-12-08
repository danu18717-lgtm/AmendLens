"""Render bounded explanations from trusted evidence, leaving quotations in evidence."""
from dataclasses import dataclass
from datetime import date
import re
from typing import Literal

from .awareness_language import TERMINOLOGY, label
from .awareness_routing import COMPARE, DUTIES, PRACTICAL, SCHEDULE_ORDINALS, SIGNIFICANCE
from .citizen_statutes import guide_rows, guides_for
from .rights_overview import grouped_rights, overview_targets, rights_explanation
from .retrieval_lexical import normalize

MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "kn": "ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್".split(),
}
AGE = r"(?:[0-9]{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen)"
AGES = {word: str(n) for n, word in enumerate(
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen".split(), 1)}


@dataclass(frozen=True)
class CitizenPart:
    text: str
    kind: Literal["notice", "explanation", "statute", "amendment", "qualification", "source_label", "source_language"]
    evidence_ids: tuple[str, ...] = ()
    topic: str | None = None

# Full predicates, including their qualifications. A changed text or a longer
# clause does not inherit a paraphrase from an earlier edition.
RULES = (
    (rf"the state shall provide free and compulsory education to all children of the age of ({AGE}) to ({AGE}) years in such manner as the state may, by law, determine\.",
     "The State must provide free and compulsory education to all children aged {0} to {1}. The State decides how to provide it through law.",
     "{0}ರಿಂದ {1} ವರ್ಷದ ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬೇಕು. ಅದನ್ನು ಹೇಗೆ ಒದಗಿಸಬೇಕು ಎಂಬುದನ್ನು ರಾಜ್ಯವು ಕಾನೂನಿನ ಮೂಲಕ ನಿರ್ಧರಿಸುತ್ತದೆ."),
    (rf"the state shall endeavour to provide early childhood care and education for all children until they complete the age of ({AGE}) years\.",
     "The State must work towards providing care and early education for all children until they turn {0}.",
     "ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ {0} ವರ್ಷ ತುಂಬುವವರೆಗೆ ಆರೈಕೆ ಮತ್ತು ಆರಂಭಿಕ ಶಿಕ್ಷಣ ನೀಡಲು ರಾಜ್ಯವು ಪ್ರಯತ್ನಿಸಬೇಕು."),
    (rf"who is a parent or guardian to provide opportunities for education to his child or, as the case may be, ward between the age of ({AGE}) and ({AGE}) years\.",
     "Parents or guardians have a duty to provide opportunities for education to their children or wards aged {0} to {1}.",
     "{0}ರಿಂದ {1} ವರ್ಷದ ತಮ್ಮ ಮಗು ಅಥವಾ ಪಾಲನೆಯಲ್ಲಿರುವ ಮಗುವಿಗೆ ಶಿಕ್ಷಣದ ಅವಕಾಶ ಒದಗಿಸುವುದು ತಂದೆ, ತಾಯಿ ಅಥವಾ ಪೋಷಕರ ಕರ್ತವ್ಯ."),
    (r"no person shall be deprived of his life or personal liberty except according to procedure established by law\.",
     "No one may take away a person's life or personal liberty except through a procedure laid down by law.",
     "ಕಾನೂನಿನಲ್ಲಿ ನಿಗದಿಪಡಿಸಿದ ಕ್ರಮದ ಮೂಲಕವೇ ವ್ಯಕ್ತಿಯ ಜೀವ ಅಥವಾ ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯವನ್ನು ಕಸಿದುಕೊಳ್ಳಬಹುದು."),
    (r"no person shall be deprived of his property save by authority of law\.",
     "A person's property can be taken away only if the law allows it.",
     "ಕಾನೂನು ಅಧಿಕಾರ ನೀಡಿದಾಗ ಮಾತ್ರ ವ್ಯಕ್ತಿಯ ಆಸ್ತಿಯನ್ನು ಕಸಿದುಕೊಳ್ಳಬಹುದು."),
    (r"the state shall not deny to any person equality before the law or the equal protection of the laws within the territory of india\.",
     "Everyone in India is entitled to equality before the law and equal protection by the law.",
     "ಭಾರತದ ವ್ಯಾಪ್ತಿಯಲ್ಲಿರುವ ಪ್ರತಿಯೊಬ್ಬರಿಗೂ ಕಾನೂನಿನ ಮುಂದೆ ಸಮಾನತೆ ಮತ್ತು ಕಾನೂನಿನ ಸಮಾನ ರಕ್ಷಣೆ ದೊರೆಯಬೇಕು."),
    (r"[“\"]untouchability[”\"] is abolished and its practice in any form is forbidden\. the enforcement of any disability arising out of [“\"]untouchability[”\"] shall be an offence punishable in accordance with law\.",
     "Untouchability is abolished and forbidden in every form. Enforcing any restriction arising from untouchability is an offence punishable under law.",
     "ಅಸ್ಪೃಶ್ಯತೆಯನ್ನು ರದ್ದುಪಡಿಸಲಾಗಿದೆ. ಅದನ್ನು ಯಾವುದೇ ರೂಪದಲ್ಲಿ ಆಚರಿಸುವಂತಿಲ್ಲ. ಅದರಿಂದ ಉಂಟಾಗುವ ನಿರ್ಬಂಧವನ್ನು ಹೇರುವುದು ಕಾನೂನಿನ ಪ್ರಕಾರ ಶಿಕ್ಷಾರ್ಹ ಅಪರಾಧ."),
)


def provision_rule(row):
    if row["verification"] != "indexed_verified_edition" or row["document"] != "constitution-en":
        return None
    text = " ".join(normalize(row["excerpt"]).split()).rstrip("]")
    # Remove only the indexed heading or the leading clause markers. Never
    # match a predicate cut out of a longer source passage.
    boundary = text.partition("—")
    if boundary[1] and re.match(r"^(?:\d+\[)?\d+[a-z]*\.", boundary[0]):
        text = boundary[2].strip()
    else:
        text = re.sub(r"^(?:\d+\[)?\([a-z0-9]+\)\s*", "", text)
    for pattern, english, kannada in RULES:
        if match := re.fullmatch(pattern, text):
            return english, kannada, tuple(AGES.get(value, value) for value in match.groups())
    return None


def plain_provision(row, language):
    if rule := provision_rule(row):
        english, kannada, values = rule
        return (kannada if language == "kn" else english).format(*values)
    return None


def provision_heading(row, language):
    heading = " ".join(row.get("heading", "").split())
    if re.fullmatch(r"\([a-z0-9]+\)", heading, re.I):
        return ""
    return TERMINOLOGY["headings"].get(heading.casefold(), "") if language == "kn" else heading


def source_label(row, language):
    if row["document"] == "constitution-en" and re.match(r"^\d", row["provision"]):
        prefix = f"{label('article', language)} {row['provision']}"
        if heading := provision_heading(row, language):
            return f"{prefix} — {heading}"
        return prefix + (". ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ನೋಡಿ." if language == "kn" else ". See the official wording.")
    if row["verification"] == "verified_provision":
        reference = row["provision"]
        if language == "kn" and reference.casefold().startswith("section "):
            reference = "ಕಲಂ " + reference.split(maxsplit=1)[1]
        return f"{row['title']} — {reference}"
    return row["title"] if language == "en" else ""


def recorded_date(value, language):
    if not value:
        return None
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return None
    return f"{day.day} {MONTHS[language][day.month - 1]} {day.year}"


OPERATIONS = {
    "insertion": ("added", "ಸೇರಿಸಲಾಯಿತು"),
    "substitution": ("replaced the earlier wording of", "ಹಿಂದಿನ ಪಠ್ಯವನ್ನು ಬದಲಿಸಲಾಯಿತು"),
    "modification": ("modified", "ಮಾರ್ಪಡಿಸಲಾಯಿತು"),
    "omission": ("omitted", "ತೆಗೆದುಹಾಕಲಾಯಿತು"),
    "repeal": ("repealed", "ರದ್ದುಪಡಿಸಲಾಯಿತು"),
    "renumbering": ("renumbered", "ಸಂಖ್ಯೆಯನ್ನು ಬದಲಿಸಲಾಯಿತು"),
}


def plain_note(row, language, *, change=None, repeated=False, show_date=True):
    number, target = row["amendment"], row["provision"]
    year = change.title_year if change is not None else None
    if repeated:
        act = "ಇದೇ ತಿದ್ದುಪಡಿ" if language == "kn" else "The same amendment"
    elif year and number is not None:
        suffix = ("th" if 11 <= number % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th"))
        act = (f"{year}ರ {number}ನೇ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ ಕಾಯ್ದೆ" if language == "kn" else
               f"The {number}{suffix} Constitutional Amendment Act, {year},")
    else:
        act = f"{label('amendment', language)} {number}" if number is not None else label("amendment", language)
    provision = f"{label('article', language)} {target}" if re.match(r"^\d", target) else target
    if language == "kn" and change is not None and change.target_kind == "schedule":
        ordinal = target.casefold().removesuffix(" schedule")
        if ordinal in SCHEDULE_ORDINALS:
            provision = f"ಅನುಸೂಚಿ {SCHEDULE_ORDINALS.index(ordinal) + 1}"
    if change is not None and change.operation in OPERATIONS:
        english, kannada = OPERATIONS[change.operation]
        words = f"{act} ಮೂಲಕ {provision} {kannada}." if language == "kn" else f"{act} {english} {provision}."
    else:
        words = (f"{act} ಮತ್ತು {provision} ನಡುವಿನ ಸಂಬಂಧವನ್ನು ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿ ದಾಖಲಿಸಿದೆ." if language == "kn"
                 else f"The official footnote links {act} to {provision}.")
    if day := recorded_date(row.get("effective_date"), language) if show_date and change is not None else None:
        words = (f"{words} ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿ {day} ಅನ್ನು ಈ ಬದಲಾವಣೆಯ ಜಾರಿಗೆ ಬಂದ ದಿನಾಂಕವೆಂದು ದಾಖಲಿಸಿದೆ." if language == "kn"
                 else f"{words} The official footnote records {day} as the effective date of this change.")
    return words


def reservation_summary(rows, language):
    records = {row["provision"]: row for row in rows
               if row["verification"] == "indexed_verified_edition" and row["document"] == "constitution-en"}
    clauses = {key: " ".join(normalize(row["excerpt"]).split()) for key, row in records.items()
               if key in {"334A(1)", "334A(2)", "334A(3)", "334A(4)"}}
    periods = re.search(rf"expiration of a period of ({AGE}) years from such commencement", clauses.get("334A(1)", ""))
    framework = {
        "334A(1)": ("first census taken after commencement", "have been published", "after an exercise of delimitation"),
        "334A(2)": ("subject to the provisions of articles 239aa, 330a and 332a", "till such date as the parliament may by law determine"),
        "334A(3)": ("rotation of seats", "each subsequent exercise of delimitation", "as the parliament may by law determine"),
        "334A(4)": ("nothing in this article shall affect any representation", "until the dissolution"),
    }
    if not periods or not all(all(phrase in clauses.get(key, "") for phrase in phrases)
                              for key, phrases in framework.items()):
        return CitizenPart(
            "ಜಾರಿಗೆ ಸಂಬಂಧಿಸಿದ ಎಲ್ಲ ಷರತ್ತುಗಳನ್ನು ಇಲ್ಲಿ ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಾಗಿಲ್ಲ." if language == "kn" else
            "The available text is insufficient to explain all implementation conditions.", "notice")
    duration = AGES.get(periods[1], periods[1])
    text = (
        "ಮೀಸಲಾತಿಯ ವಿಧಿಗಳನ್ನು ಸಂವಿಧಾನಕ್ಕೆ ಸೇರಿಸುವುದು, ತಿದ್ದುಪಡಿ ಜಾರಿಗೆ ಬರುವುದು ಮತ್ತು ಮೀಸಲಾತಿ ಪ್ರಾಯೋಗಿಕವಾಗಿ ಜಾರಿಯಾಗುವುದು ಬೇರೆ ಬೇರೆ ಹಂತಗಳು. "
        "ಅನುಚ್ಛೇದ 334A ಪ್ರಕಾರ, ತಿದ್ದುಪಡಿ ಜಾರಿಗೆ ಬಂದ ನಂತರ ನಡೆಯುವ ಮೊದಲ ಜನಗಣತಿಯ ಸಂಬಂಧಿತ ಅಂಕಿಅಂಶಗಳು ಪ್ರಕಟವಾಗಬೇಕು. "
        "ಆ ಬಳಿಕ ಈ ಉದ್ದೇಶಕ್ಕಾಗಿ ಕ್ಷೇತ್ರ ಮರುವಿಂಗಡಣೆ ನಡೆದ ಮೇಲೆ ಮೀಸಲಾತಿ ಜಾರಿಗೆ ಬರುತ್ತದೆ. "
        f"ಪಠ್ಯದಲ್ಲಿ ಜಾರಿಗೆ ಬಂದ ದಿನದಿಂದ {duration} ವರ್ಷಗಳ ಅವಧಿ ಇದೆ. ಅನುಚ್ಛೇದಗಳು 239AA, 330A ಮತ್ತು 332Aಗೆ ಒಳಪಟ್ಟು, "
        "ಮೀಸಲು ಸ್ಥಾನಗಳು ಸಂಸತ್ತು ಕಾನೂನಿನ ಮೂಲಕ ನಿಗದಿಪಡಿಸುವ ದಿನದವರೆಗೆ ಮುಂದುವರಿಯುತ್ತವೆ. "
        "ಮುಂದಿನ ಪ್ರತಿ ಕ್ಷೇತ್ರ ಮರುವಿಂಗಡಣೆಯ ಬಳಿಕ ಸಂಸತ್ತು ಕಾನೂನಿನ ಮೂಲಕ ನಿರ್ಧರಿಸುವಂತೆ ಮೀಸಲು ಸ್ಥಾನಗಳ ಸರದಿ ಬದಲಾಗುತ್ತದೆ. "
        "ಈಗಿನ ಸದನಗಳು ವಿಸರ್ಜನೆಯಾಗುವವರೆಗೆ ಅವುಗಳ ಪ್ರಾತಿನಿಧ್ಯಕ್ಕೆ ಈ ವಿಧಿಯಿಂದ ಬದಲಾವಣೆಯಾಗುವುದಿಲ್ಲ. "
        "ಈ ಷರತ್ತುಗಳು ಈಗಾಗಲೇ ಪೂರ್ತಿಯಾಗಿವೆ ಎಂದು ಈ ಮೂಲಗಳು ಖಚಿತಪಡಿಸುವುದಿಲ್ಲ."
        if language == "kn" else
        "Adding the reservation provisions, bringing the amendment into force, and applying the reservation in practice are separate steps. "
        "Under Article 334A, the relevant figures from the first census after the amendment comes into force must be published. "
        "The reservation takes effect after constituencies are then redrawn for this purpose. "
        f"The text sets a {duration}-year period from commencement. Subject to Articles 239AA, 330A and 332A, "
        "reserved seats continue until a date Parliament sets by law. Rotation takes effect after each later delimitation "
        "as Parliament determines by law. Existing representation is unaffected until the current houses are dissolved. "
        "These sources do not establish that the conditions have been met."
    )
    return CitizenPart(text, "qualification", tuple(records[key]["id"] for key in framework))


def citizen_parts(language, text, rows, state, summary, reservation, *, relationships=None):
    text = normalize(text)
    significance, practical, compare = (pattern.search(text) for pattern in (SIGNIFICANCE, PRACTICAL, COMPARE))
    notes = [row for row in rows if row["verification"] == "reviewed_mapping"]
    meanings = {row["id"]: meaning for row in rows if (meaning := plain_provision(row, language))}
    parts = [CitizenPart(summary, "notice")] if state not in {"verified_lookup", "verified_excerpt"} else []
    for guide in guides_for(text):
        support = guide_rows(guide, rows, dict.get)
        if len(support) == len(guide.provisions):
            parts.append(CitizenPart(getattr(guide, language), "statute", tuple(row["id"] for row in support)))
    reservation_ids = set()
    if reservation:
        condition = reservation_summary(rows, language)
        parts.append(condition)
        reservation_ids.update(condition.evidence_ids)
    elif compare and len(rows) > 1:
        if len(meanings) > 1:
            parts.append(CitizenPart("ಪ್ರತಿಯೊಂದು ವಿಧಿ ಏನು ಹೇಳುತ್ತದೆ ಎಂಬುದನ್ನು ಹೋಲಿಸಿ." if language == "kn" else
                                     "Here is what each provision says.", "notice"))
        else:
            parts.append(CitizenPart(
                "ವಿಧಿಗಳ ನಡುವಿನ ವ್ಯತ್ಯಾಸವನ್ನು ವಿವರಿಸಲು ಸಾಕಷ್ಟು ಪರಿಶೀಲಿತ ಮಾಹಿತಿ ಇಲ್ಲ. ಅವುಗಳ ಅಧಿಕೃತ ಪಠ್ಯ ಲಭ್ಯವಿದೆ."
                if language == "kn" else
                "You can compare the official wording. The verified material here is insufficient for a plain-language comparison.",
                "notice"))
    elif significance and not meanings:
        parts.append(CitizenPart("ಈ ಬದಲಾವಣೆಯ ಮಹತ್ವವನ್ನು ವಿವರಿಸಲು ಇಲ್ಲಿ ಸಾಕಷ್ಟು ಪರಿಶೀಲಿತ ಪಠ್ಯವಿಲ್ಲ." if language == "kn"
                                 else "The sources show the official wording or what changed. They are insufficient to explain its wider significance.",
                                 "notice"))
    if DUTIES.fullmatch(text) and rows:
        parts.append(CitizenPart("ಮೂಲಭೂತ ಕರ್ತವ್ಯಗಳು ನಾಗರಿಕರಿಗೆ ಸಂವಿಧಾನ ತಿಳಿಸುವ ಹೊಣೆಗಾರಿಕೆಗಳು." if language == "kn" else
                                 "Fundamental duties are responsibilities that the Constitution sets out for citizens.",
                                 "explanation", tuple(row["id"] for row in rows)))
    overview = overview_targets(text)
    if re.fullmatch(r"article 16\(2\)[?.! ]*", text):
        overview = {"16(2)"}
    overview_rows = [row for row in rows if row["provision"] in overview]
    groups = dict(grouped_rights(overview_rows, language))
    group_starts = {ids[0]: ids for ids in groups}
    grouped_ids = {key for ids in groups for key in ids}
    if practical and not reservation:
        parts.append(CitizenPart("ಈ ಪಠ್ಯದಿಂದ ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯ ಫಲಿತಾಂಶವನ್ನು ಹೇಳಲು ಸಾಧ್ಯವಿಲ್ಲ." if language == "kn" else
                                 "The verified text can explain the rule. It does not establish what will happen in a particular situation.",
                                 "notice"))
    described = set()
    by_provision = {(row["version"], row["provision"]): row for row in rows if row["id"] in meanings}
    ordered = []
    for row in notes:
        ordered.append(row)
        if related := by_provision.get((row["version"], row["provision"])):
            ordered.append(related)
    ordered.extend(row for row in rows if row["verification"] != "reviewed_mapping")
    amendments_seen, dates_seen = set(), set()
    for row in ordered:
        if row["id"] in reservation_ids:
            continue
        kind = "source_label"
        topic = None
        if row["verification"] == "reviewed_mapping":
            kind = "amendment"
            number = row["amendment"]
            change_date = (number, row.get("effective_date"))
            change = relationships.get(row["id"]) if relationships is not None else None
            words = plain_note(row, language, change=change, repeated=number in amendments_seen,
                               show_date=change_date not in dates_seen)
            amendments_seen.add(number)
            dates_seen.add(change_date)
        elif row["provision"] in overview and (meaning := rights_explanation(row, language)):
            if row["id"] in grouped_ids:
                if ids := group_starts.get(row["id"]):
                    parts.append(CitizenPart(groups[ids], "explanation", ids))
                continue
            kind, words = "explanation", meaning
        elif row["id"] in meanings:
            kind = "explanation"
            words = f"{label('article', language)} {row['provision']}. {meanings[row['id']]}"
            if heading := provision_heading(row, language):
                topic = f"{label('article', language)} {row['provision']} — {heading}"
        else:
            words = source_label(row, language)
        key = (words, row["id"])
        if words and key not in described:
            parts.append(CitizenPart(words, kind, (row["id"],), topic))
            described.add(key)
    if language == "kn" and rows:
        parts.append(CitizenPart("ಇದು ತಿಳುವಳಿಕೆಗೆ ನೀಡಿದ ವಿವರಣೆ. ಉಲ್ಲೇಖಗಳು ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಮೂಲಪಾಠದಿಂದ ಬಂದಿವೆ.", "source_language"))
    return parts or [CitizenPart(summary, "notice")]
