"""Conservative claim checks for reviewed bilingual renderings and cited passages."""
from dataclasses import asdict, replace
from enum import Enum
import re

from .awareness_language import label
from .awareness_routing import article_root
from .citizen_statutes import GUIDES, guide_rows
from .rights_overview import grouped_rights, rights_explanation
from .citation_validation import dates
from .citizen_explanation import (
    AGES, CitizenPart, plain_note, plain_provision, provision_heading,
    provision_rule, recorded_date, reservation_summary, source_label,
)
from .retrieval_lexical import normalize


class ClaimOutcome(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partially_supported"
    CONTRADICTED = "contradicted"
    UNVERIFIABLE = "unverifiable"


def wording(text):
    return " ".join(normalize(text).split())


def related_qualification(source, qualifier):
    return (source.document, source.version, article_root(source.provision)) == (
        qualifier.document, qualifier.version, article_root(qualifier.provision))


# These patterns diagnose a few explicit conflicts. They cannot establish support.
AGE_RANGE = re.compile(
    r"(?:\baged\s+(\w+)\s+to\s+(\w+)\b|([\d]+|ಆರು|ಆರ)ರಿಂದ\s+([\d]+|ಹದಿನಾಲ್ಕು)\s+ವರ್ಷ)"
)
AGE_WORDS = {"ಆರು": "6", "ಆರ": "6", "ಹದಿನಾಲ್ಕು": "14", **AGES}
REVERSED_EDUCATION = re.compile(
    r"\bstate (?:must not|shall not|need not) provide free and compulsory education\b"
    r"|ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ (?:ನೀಡಬಾರದು|ನೀಡಬೇಕಾಗಿಲ್ಲ)"
)
IMMEDIATE_RESERVATION = re.compile(
    r"\b(?:reservation|reserved seats) (?:takes? effect|appl(?:y|ies)) (?:immediately|without (?:a census|delimitation))"
    r"|ಮೀಸಲಾತಿ (?:ತಕ್ಷಣ|ಕ್ಷೇತ್ರ ಮರುವಿಂಗಡಣೆ ಇಲ್ಲದೆ) ಜಾರಿಗೆ"
)


class ClaimVerifier:
    def __init__(self, records, language, relationships=None):
        self.records = records
        self.language = language
        self.relationships = relationships if relationships is not None else {}

    def provision(self, text, row):
        expected = plain_provision(row, self.language)
        if expected is None:
            return ClaimOutcome.UNVERIFIABLE
        prefix = f"{label('article', self.language)} {row['provision']}."
        observed = wording(text)
        if observed in {wording(expected), wording(f"{prefix} {expected}")}:
            return ClaimOutcome.SUPPORTED
        if row["provision"].upper() == "21A":
            if REVERSED_EDUCATION.search(observed):
                return ClaimOutcome.CONTRADICTED
            if match := AGE_RANGE.search(observed):
                values = tuple(AGE_WORDS.get(value, value) for value in match.groups() if value)
                if values != provision_rule(row)[2] and all(value.isdecimal() for value in values):
                    return ClaimOutcome.CONTRADICTED
            first_sentence, separator, _ = wording(expected).partition(". ")
            if separator and observed in {first_sentence + ".", wording(f"{prefix} {first_sentence}.")}:
                return ClaimOutcome.PARTIAL
        return ClaimOutcome.UNVERIFIABLE

    def check_part(self, part, selected):
        if part.kind in {"notice", "source_language"}:
            return ClaimOutcome.SUPPORTED, part
        if not part.evidence_ids or not set(part.evidence_ids) <= selected:
            return ClaimOutcome.UNVERIFIABLE, None
        records = [self.records.get(key) for key in part.evidence_ids]
        if any(record is None for record in records):
            return ClaimOutcome.UNVERIFIABLE, None
        if part.kind == "statute":
            for guide in GUIDES:
                matched = guide_rows(guide, records, getattr)
                if (len(matched) == len(guide.provisions)
                        and tuple(record.id for record in matched) == part.evidence_ids
                        and part.text == getattr(guide, self.language)):
                    return ClaimOutcome.SUPPORTED, part
            return ClaimOutcome.UNVERIFIABLE, None
        rows = [asdict(record) for record in records]
        text = wording(part.text)
        if part.kind == "qualification":
            expected = reservation_summary(rows, self.language)
            if expected.kind == "qualification" and set(expected.evidence_ids) == set(part.evidence_ids):
                if text == wording(expected.text):
                    return ClaimOutcome.SUPPORTED, expected
                if IMMEDIATE_RESERVATION.search(text):
                    return ClaimOutcome.CONTRADICTED, None
            return ClaimOutcome.UNVERIFIABLE, None
        if len(rows) != 1:
            if part.kind == "explanation" and (part.evidence_ids, part.text) in grouped_rights(rows, self.language):
                return ClaimOutcome.SUPPORTED, replace(part, topic=None)
            return ClaimOutcome.UNVERIFIABLE, None
        row = rows[0]
        if part.kind == "amendment" and row["verification"] == "reviewed_mapping":
            change = self.relationships.get(row["id"])
            if change is None or change.source != records[0]:
                return ClaimOutcome.UNVERIFIABLE, None
            expected = plain_note(row, self.language, change=change)
            variants = {wording(plain_note(row, self.language, change=change, repeated=repeated, show_date=show_date))
                        for repeated in (False, True) for show_date in (False, True)}
            if text in variants:
                return ClaimOutcome.SUPPORTED, replace(part, text=expected, topic=None)
            date = recorded_date(row["effective_date"], self.language)
            observed_dates = dates(text)
            if date and observed_dates and not observed_dates <= {wording(date), row["effective_date"]}:
                return ClaimOutcome.CONTRADICTED, None
        if part.kind == "source_label" and text == wording(source_label(row, self.language)):
            return ClaimOutcome.SUPPORTED, replace(part, topic=None)
        if part.kind == "explanation":
            meaning = rights_explanation(row, self.language)
            if meaning and part.text == meaning:
                return ClaimOutcome.SUPPORTED, replace(part, topic=None)
            if any(key not in part.evidence_ids
                   and (qualifier := self.records.get(key)) is not None
                   and qualifier.verification == "indexed_verified_edition"
                   and qualifier.kind in {"proviso", "explanation"}
                   and related_qualification(records[0], qualifier) for key in selected):
                return ClaimOutcome.UNVERIFIABLE, None
            outcome = self.provision(part.text, row)
            if outcome in {ClaimOutcome.SUPPORTED, ClaimOutcome.PARTIAL}:
                prefix = f"{label('article', self.language)} {row['provision']}"
                heading = provision_heading(row, self.language)
                return outcome, replace(part, text=f"{prefix}. {plain_provision(row, self.language)}",
                                        topic=f"{prefix} — {heading}" if heading else None)
            return outcome, None
        return ClaimOutcome.UNVERIFIABLE, None

    def check_generated(self, claim, supplied):
        record = self.records.get(claim.source_id)
        source = supplied.get(claim.source_id)
        if record is None or source is None or claim.excerpt != record.excerpt.strip() or source.excerpt != record.excerpt:
            return ClaimOutcome.UNVERIFIABLE
        return self.provision(claim.text, asdict(record))
