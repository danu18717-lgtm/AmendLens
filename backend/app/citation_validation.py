"""Release-time citation integrity checks against the loaded verified snapshot."""
from dataclasses import dataclass
from enum import Enum
import re
from time import perf_counter

from .awareness_context import VERIFIED
from .awareness_grounding import DATE, validate_claim, validate_conversational_claim
from .awareness_models import EvidenceSource
from .awareness_routing import LIST_AMENDMENTS, LIST_ARTICLES, PROVISION_NUMBER
from .citizen_explanation import MONTHS, recorded_date
from .retrieval_lexical import AMENDMENT, normalize
from .structured_awareness import TITLES, claim_content, localized_limit


class CitationOutcome(str, Enum):
    VALID = "valid"
    PARTIALLY_VALID = "partially_valid"
    INVALID = "invalid"
    UNVERIFIABLE = "unverifiable"


@dataclass(frozen=True)
class CitationValidation:
    outcome: CitationOutcome
    defects: tuple[str, ...] = ()
    # Citation checks establish provenance, not entailment or legal correctness.
    semantic_correctness_verified: bool = False
    publication_ms: float = 0


ACT_YEAR = re.compile(r",\s*(\d{4})\b")
YEAR = re.compile(r"(?<!\d)(?:1[789]|20|21)\d{2}(?!\d)")
KANNADA_DATE = re.compile(r"\b\d{1,2}\s+(?:" + "|".join(map(normalize, MONTHS["kn"])) + r")\s+\d{4}(?!\d)")
PDF_PAGES = re.compile(r"(?:\bpdf\s+(?:p(?:ages?)?\.?|pp\.)|pdf\s+ಪುಟ)\s*(\d+)(?:\s*[-–—]\s*(\d+))?")
ARTICLE_REFERENCE = re.compile(
    r"(?:\barticles?\s*|ಅನುಚ್ಛೇದ(?:ಗಳು)?\s*|ವಿಧಿ\s*|ಆರ್ಟಿಕಲ್\s*)(\d+[a-z]{0,3}(?:\([a-z0-9]+\)){0,4})(?![a-z0-9])"
)
PROVISION = re.compile(r"\d+[a-z]{0,3}(?:\([a-z0-9]+\))*", re.I)
GROUNDED_STATUSES = {"verified_lookup", "verified_excerpt", "explained", "provider_fallback"}
NO_SUPPORT_STATUSES = {"clarification_required", "no_relevant_evidence", "unsupported_legal_domain",
                       "insufficient_verified_evidence", "retrieval_unavailable"}


def amendment_numbers(text):
    numbers = {int(next(value for value in match if value)) for match in AMENDMENT.findall(text)}
    numbers.update(int(number) for group in LIST_AMENDMENTS.findall(text) for number in re.findall(r"\d+", group))
    return numbers


def article_numbers(text):
    numbers = set(ARTICLE_REFERENCE.findall(text))
    numbers.update(number for group in LIST_ARTICLES.findall(text) for number in re.findall(PROVISION_NUMBER, group))
    return numbers


def dates(text):
    return set(DATE.findall(text)) | set(KANNADA_DATE.findall(text))


def current_article_numbers(evidence):
    return {source.provision.split("(")[0] for source in evidence
            if source.document == "constitution-en" and source.verification == "indexed_verified_edition"
            and PROVISION.fullmatch(source.provision)}


class CitationValidator:
    def __init__(self, records):
        self.records = records

    def row_error(self, row):
        record = self.records.get(row.get("id"))
        if record is None or record.verification not in VERIFIED:
            return "unknown_or_unverified_evidence"
        if any(field not in row and EvidenceSource.model_fields[field].is_required()
               for field in EvidenceSource.model_fields):
            return "malformed_answer_data"
        if (any(row.get(field) != getattr(record, field) for field in EvidenceSource.model_fields)
                or row.get("heading", "") != record.heading
                or not 1 <= record.first_page <= record.last_page):
            return "source_metadata_mismatch"
        return None

    def check_text(self, text, records):
        if len(records) == 1 and text == records[0].title:
            return True
        prose = normalize(text)
        articles = set()
        amendments = set()
        effective_dates = set()
        act_years = set()
        for record in records:
            quote = normalize(record.excerpt)
            articles.update(article_numbers(quote))
            amendments.update(amendment_numbers(quote))
            if record.document == "constitution-en" and PROVISION.fullmatch(record.provision):
                provision = normalize(record.provision)
                articles.update({provision, provision.split("(")[0]})
            if record.amendment is not None:
                amendments.add(record.amendment)
            if record.amendment is not None or record.verification == "verified_provision":
                title = record.heading if record.verification == "reviewed_mapping" else record.title
                if match := ACT_YEAR.search(title):
                    act_years.add(match[1])
            act_years.update(YEAR.findall(DATE.sub("", quote)))
            if record.effective_date:
                act_years.add(record.effective_date[:4])
                effective_dates.add(record.effective_date)
                for language in MONTHS:
                    if label := recorded_date(record.effective_date, language):
                        effective_dates.add(normalize(label))
        stated_dates = dates(prose)
        date_free = PDF_PAGES.sub("", KANNADA_DATE.sub("", DATE.sub("", prose)))
        return (article_numbers(prose) <= articles
                and amendment_numbers(prose) <= amendments
                and stated_dates <= effective_dates
                and all(any(record.first_page <= int(first) <= int(last or first) <= record.last_page
                            for record in records) for first, last in PDF_PAGES.findall(prose))
                and set(YEAR.findall(date_free)) <= act_years)

    def validate(self, public, parts, supplied_rows, generated_sources, structured=None, claim_projection=None,
                 *, conversational=False, headings=None):
        defects = set()
        publication_ms = 0
        rows = {row["id"]: row for row in supplied_rows}
        evidence = {source.id: source for source in public.evidence}
        trusted = {}
        for key, source in evidence.items():
            record = self.records.get(key)
            row = rows.get(key)
            if row is None:
                defects.add("evidence_not_supplied")
            elif error := self.row_error(row):
                defects.add(error)
            elif any(value != getattr(record, name) for name, value in source.model_dump().items()):
                defects.add("source_metadata_mismatch")
            else:
                trusted[key] = record

        if (len(evidence) != len(public.evidence) or len(public.evidence_ids) != len(evidence)
                or set(public.evidence_ids) != evidence.keys()
                or not set(public.qualification_evidence_ids) <= trusted.keys()):
            defects.add("missing_or_duplicate_citation")
        if ((public.status in NO_SUPPORT_STATUSES and evidence)
                or (public.status in GROUNDED_STATUSES and not evidence)
                or (public.status == "explained" and not public.claims)):
            defects.add("status_support_mismatch")

        checked = set()

        def check(text, ids):
            key = (text, tuple(ids))
            if key in checked:
                return
            checked.add(key)
            if not ids or not set(ids) <= trusted.keys():
                defects.add("missing_claim_support")
            elif not self.check_text(text, [trusted[key] for key in ids]):
                defects.add("claim_metadata_mismatch")

        for part in parts:
            if part.kind not in {"notice", "source_language"}:
                check(part.text, part.evidence_ids)
            elif part.evidence_ids:
                defects.add("unexpected_notice_citation")
        for claim in public.claims:
            check(claim.text, (claim.source_id,))
            supplied = generated_sources.get(claim.source_id)
            if supplied is None or claim.source_id not in trusted or supplied != evidence[claim.source_id]:
                defects.add("generation_evidence_not_supplied")
            elif not claim.excerpt or claim.excerpt not in supplied.excerpt:
                defects.add("quotation_not_supplied")
            else:
                try:
                    if conversational:
                        validate_conversational_claim(claim, supplied, public.language, headings)
                    else:
                        validate_claim(claim, supplied, public.language)
                except ValueError:
                    defects.add("unsupported_generated_claim")

        if structured is not None:
            if structured.evidence != public.evidence:
                defects.add("projected_source_mismatch")
            publication_start = perf_counter()
            if (structured.official_references != public.official_references
                    or structured.clarification_question != public.clarification_question
                    or structured.disclaimer != public.disclaimer
                    or structured.coverage_limitations != list(dict.fromkeys(
                        localized_limit(value, public.language) for value in public.coverage_limitations))
                    or any(section.title != TITLES[section.kind][public.language == "kn"] for section in structured.sections)
                    or (claim_projection is not None
                        and list(map(claim_content, structured.claims)) != claim_projection)):
                defects.add("projected_content_mismatch")
            publication_ms = (perf_counter() - publication_start) * 1000
            expected_claims = {(claim.text, claim.source_id, claim.excerpt) for claim in public.claims}
            projected_claims = set()
            for claim in structured.claims:
                if claim.evidence_ids:
                    check(claim.text, claim.evidence_ids)
                if claim.kind == "generated" and len(claim.evidence_ids) == 1 and claim.support_span:
                    key = claim.evidence_ids[0]
                    if key in trusted:
                        start, end = claim.support_span
                        projected_claims.add((claim.text, key, trusted[key].excerpt[start:end]))
            if projected_claims != expected_claims:
                defects.add("projected_generated_claim_mismatch")
            # These fields refer to the checked cards. Recheck the graph at delivery
            # so even a projection changed after construction fails closed.
            try:
                structured.validate_links()
            except ValueError:
                defects.add("broken_citation_links")
        elif (set(public.constitutional_articles) != current_article_numbers(evidence.values())
              or set(public.amendment_references) != {
                  source.amendment for source in evidence.values() if source.amendment is not None}):
            defects.add("legacy_metadata_mismatch")

        if defects:
            outcome = CitationOutcome.PARTIALLY_VALID if trusted else CitationOutcome.INVALID
        else:
            outcome = CitationOutcome.VALID if evidence else CitationOutcome.UNVERIFIABLE
        return CitationValidation(outcome, tuple(sorted(defects)), publication_ms=publication_ms)
