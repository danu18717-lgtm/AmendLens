"""A compact, versioned projection of the existing awareness answer."""
from collections import defaultdict
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .awareness_context import VERIFIED
from .awareness_models import EvidenceSource, OfficialReference, Status
from .awareness_routing import ACTION, COMPARE, EXPLANATION, HISTORY, PRACTICAL, SIGNIFICANCE
from .contracts import Language
from .retrieval import statutory_domains
from .retrieval_lexical import normalize

Nonempty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Intent = Literal["lookup", "explanation", "amendment", "significance", "comparison", "legal_scenario",
                 "practical_effect", "reservation_conditions", "clarification", "outside_scope"]
SectionKind = Literal["answer", "explanation", "comparison", "situation", "constitutional_provisions",
                      "statutory_provisions", "amendments", "qualifications", "next_steps", "official_quotations",
                      "official_references", "coverage", "clarification", "disclaimer"]
TITLES = {
    "answer": ("Answer", "ಉತ್ತರ"),
    "explanation": ("In simple words", "ಸರಳವಾಗಿ"),
    "comparison": ("Compare the provisions", "ವಿಧಿಗಳ ಹೋಲಿಕೆ"),
    "situation": ("Your question", "ನಿಮ್ಮ ಪ್ರಶ್ನೆ"),
    "constitutional_provisions": ("Constitutional provisions", "ಸಂವಿಧಾನದ ವಿಧಿಗಳು"),
    "statutory_provisions": ("Statutory provisions", "ಶಾಸನದ ವಿಧಿಗಳು"),
    "amendments": ("Amendments", "ತಿದ್ದುಪಡಿಗಳು"),
    "qualifications": ("Conditions and limits", "ಷರತ್ತುಗಳು ಮತ್ತು ಮಿತಿಗಳು"),
    "next_steps": ("What you can check", "ನೀವು ಪರಿಶೀಲಿಸಬಹುದಾದದ್ದು"),
    "official_quotations": ("Official wording and sources", "ಅಧಿಕೃತ ಪಠ್ಯ ಮತ್ತು ಮೂಲಗಳು"),
    "official_references": ("Official reference links", "ಅಧಿಕೃತ ಉಲ್ಲೇಖ ಕೊಂಡಿಗಳು"),
    "coverage": ("What the sources cover", "ಮೂಲಗಳು ತಿಳಿಸುವ ಮಿತಿ"),
    "clarification": ("More detail needed", "ಇನ್ನಷ್ಟು ವಿವರ ಬೇಕು"),
    "disclaimer": ("Legal awareness", "ಕಾನೂನು ಅರಿವು"),
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ResponseClaim(StrictModel):
    id: Nonempty
    kind: Literal["deterministic", "generated", "qualification", "source_label", "unavailable", "navigation", "notice"]
    text: Nonempty
    evidence_ids: list[Nonempty] = Field(default_factory=list)
    support_span: tuple[int, int] | None = None


class ResponseSection(StrictModel):
    kind: SectionKind
    title: Nonempty
    claim_ids: list[Nonempty] = Field(default_factory=list)
    evidence_ids: list[Nonempty] = Field(default_factory=list)
    reference_indices: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list)


class ProvisionReference(StrictModel):
    provision: Nonempty
    document: Nonempty
    evidence_ids: list[Nonempty] = Field(min_length=1)


class AmendmentReference(StrictModel):
    number: int = Field(gt=0)
    evidence_ids: list[Nonempty] = Field(min_length=1)


class Processing(StrictModel):
    elapsed_ms: float = Field(ge=0, allow_inf_nan=False)
    method: Literal["verified_sources", "generated", "unavailable"]


class StructuredAwarenessResponse(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    status: Status
    language: Language
    response_script: Literal["en", "kn", "kn-Latn"] | None = None
    question_intent: Intent
    summary_claim_id: Nonempty
    sections: list[ResponseSection] = Field(min_length=1)
    claims: list[ResponseClaim] = Field(min_length=1)
    evidence: list[EvidenceSource]
    official_references: list[OfficialReference]
    constitutional_articles: list[ProvisionReference]
    constitutional_amendments: list[AmendmentReference]
    statutory_provisions: list[ProvisionReference]
    coverage_limitations: list[Nonempty]
    clarification_question: Nonempty | None = None
    disclaimer: Nonempty
    processing: Processing

    @model_validator(mode="after")
    def validate_links(self):
        sources = {source.id: source for source in self.evidence}
        claims = {claim.id: claim for claim in self.claims}
        if len(sources) != len(self.evidence) or len(claims) != len(self.claims):
            raise ValueError("duplicate evidence or claim ID")
        if any(source.verification not in VERIFIED for source in sources.values()):
            raise ValueError("unverified source in evidence")
        for claim in self.claims:
            grounded = claim.kind in {"deterministic", "generated", "qualification", "source_label", "navigation"}
            if bool(claim.evidence_ids) != grounded or not set(claim.evidence_ids) <= sources.keys():
                raise ValueError("invalid claim evidence association")
            if claim.kind == "generated":
                if len(claim.evidence_ids) != 1 or claim.support_span is None:
                    raise ValueError("generated claim requires one evidence span")
                start, end = claim.support_span
                if not 0 <= start < end <= len(sources[claim.evidence_ids[0]].excerpt):
                    raise ValueError("generated claim span outside evidence")
            elif claim.support_span is not None:
                raise ValueError("span is reserved for generated claims")
        assigned = set()
        kinds = set()
        for section in self.sections:
            section_claims = set(section.claim_ids)
            if section.kind in kinds or assigned & section_claims:
                raise ValueError("duplicate section or repeated claims")
            kinds.add(section.kind)
            assigned.update(section_claims)
            identified_content = {"coverage": self.coverage_limitations, "clarification": self.clarification_question,
                                  "disclaimer": self.disclaimer}.get(section.kind)
            if not (section_claims or section.evidence_ids or section.reference_indices or identified_content):
                raise ValueError("empty response section")
            if not section_claims <= claims.keys() or not set(section.evidence_ids) <= sources.keys():
                raise ValueError("invalid section association")
            if any(index >= len(self.official_references) for index in section.reference_indices):
                raise ValueError("invalid official reference index")
            if section.kind == "official_references":
                if not section.reference_indices or section_claims or section.evidence_ids:
                    raise ValueError("reference links must remain separate from evidence")
            elif section.reference_indices:
                raise ValueError("official reference links in a substantive section")
            if section.kind == "official_quotations" and section_claims:
                raise ValueError("official quotations must reference source wording")
            if section.kind == "statutory_provisions" and any(
                    sources[key].verification != "verified_provision" for key in section.evidence_ids):
                raise ValueError("statutory section requires verified statutory text")
            if section.kind in {"qualifications", "constitutional_provisions", "statutory_provisions",
                                "amendments", "next_steps", "official_quotations"} and not section.evidence_ids:
                raise ValueError("substantive section has no evidence")
            if any(not set(claims[key].evidence_ids) <= set(section.evidence_ids) for key in section_claims):
                raise ValueError("section is missing claim evidence")
        if (not self.sections or self.sections[0].kind != "answer"
                or self.sections[0].claim_ids != [self.summary_claim_id] or assigned != claims.keys()):
            raise ValueError("summary and claim layout must be complete")
        for group, verification in ((self.constitutional_articles, {"indexed_verified_edition", "reviewed_mapping"}),
                                    (self.statutory_provisions, {"verified_provision"})):
            for provision in group:
                if any(key not in sources or sources[key].provision != provision.provision
                       or sources[key].document != provision.document or sources[key].verification not in verification
                       for key in provision.evidence_ids):
                    raise ValueError("provision does not match its evidence")
        for amendment in self.constitutional_amendments:
            if any(key not in sources or sources[key].amendment != amendment.number for key in amendment.evidence_ids):
                raise ValueError("amendment does not match its evidence")
        return self


def classify_intent(text, status, reservation):
    text = normalize(text)
    if status == "clarification_required":
        return "clarification"
    if reservation:
        return "reservation_conditions"
    if COMPARE.search(text):
        return "comparison"
    if SIGNIFICANCE.search(text):
        return "significance"
    if PRACTICAL.search(text):
        return "practical_effect"
    if (ACTION.search(text) or statutory_domains(text)
            or re.search(r"\bmy (?:property|land|employer|child|salary)\b|ನನ್ನ (?:ಆಸ್ತಿ|ಸಂಬಳ|ಮಗು)", text)
            or status in {"unsupported_legal_domain", "insufficient_verified_evidence"}):
        return "legal_scenario"
    if status == "no_relevant_evidence":
        return "outside_scope"
    if HISTORY.search(text):
        return "amendment"
    if EXPLANATION.search(text):
        return "explanation"
    return "lookup"


def localized_limit(value, language):
    if language == "en" or re.search(r"[\u0c85-\u0cb9]", value):
        return value
    domains = {
        "criminal": "ಅಪರಾಧ", "employment": "ಉದ್ಯೋಗ", "family": "ಕುಟುಂಬ",
        "consumer": "ಗ್ರಾಹಕ", "cyber": "ಸೈಬರ್ ಅಪರಾಧ",
    }
    if match := re.fullmatch(r"No verified current (\w+) statutory text in this index\.", value):
        if domain := domains.get(match[1]):
            return f"{domain}ಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಜಾರಿಯಲ್ಲಿರುವ ಪರಿಶೀಲಿತ ಕಾನೂನು ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ."
    if match := re.match(r"(Article|Amendment) (\d+[A-Z]*(?:\([^)]*\))*):", value):
        term = "ಅನುಚ್ಛೇದ" if match[1] == "Article" else "ತಿದ್ದುಪಡಿ"
        return f"{term} {match[2]}ಕ್ಕೆ ಪರಿಶೀಲಿತ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ."
    if value.startswith("Returned English source wording."):
        return "ಉಲ್ಲೇಖಗಳು ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಮೂಲಪಾಠದಿಂದ ಬಂದಿವೆ. ಕನ್ನಡ ಸಂವಿಧಾನದ ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಇಲ್ಲಿ ಹುಡುಕಲು ಸಾಧ್ಯವಿಲ್ಲ."
    if value.startswith("Act title years,"):
        return "ಕಾಯ್ದೆಯ ವರ್ಷ, ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಾದ ಜಾರಿಗೆ ಬಂದ ದಿನ ಮತ್ತು ಪ್ರಾಯೋಗಿಕ ಅನುಷ್ಠಾನ ಬೇರೆ. ಪ್ರಾಯೋಗಿಕ ಅನುಷ್ಠಾನವನ್ನು ಇಲ್ಲಿ ಪರಿಶೀಲಿಸಿಲ್ಲ."
    if value.startswith("No reviewed amendment relationship"):
        return "ಈ ಅನುಚ್ಛೇದಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಪರಿಶೀಲಿತ ತಿದ್ದುಪಡಿ ವಿವರ ಲಭ್ಯವಿಲ್ಲ."
    return "ಈ ಉತ್ತರಕ್ಕೆ ಲಭ್ಯವಿರುವ ಪರಿಶೀಲಿತ ಮೂಲಗಳು ಸೀಮಿತವಾಗಿವೆ."


def claim_content(claim):
    return claim.kind, claim.text, tuple(claim.evidence_ids), claim.support_span


def build_structure(public, parts, text, reservation, claim_projection=None):
    language = public.language
    intent = classify_intent(text, public.status, reservation)
    evidence = {source.id: source for source in public.evidence}
    articles, statutes, amendments = defaultdict(list), defaultdict(list), defaultdict(list)
    for source in public.evidence:
        if source.verification == "verified_provision":
            statutes[source.document, source.provision].append(source.id)
        elif (source.document == "constitution-en" and re.match(r"^\d", source.provision)
              and source.verification == "indexed_verified_edition"):
            articles[source.document, source.provision].append(source.id)
        if source.amendment is not None:
            amendments[source.amendment].append(source.id)

    items = []
    has_explanation = bool(public.claims) or any(part.kind in {"explanation", "statute", "amendment", "qualification"} for part in parts)
    kept_source_label = False
    for claim in public.claims:
        start = evidence[claim.source_id].excerpt.index(claim.excerpt)
        items.append(("explanation", "generated", claim.text, [claim.source_id], (start, start + len(claim.excerpt))))
    for part in parts:
        if part.kind == "source_language":
            continue
        if part.kind == "source_label":
            if has_explanation or kept_source_label:
                continue
            kept_source_label = True
        if part.kind == "notice":
            items.append(("coverage", "unavailable", part.text, [], None))
        elif part.kind == "explanation" and part.topic == "summary":
            items.insert(0, ("answer", "deterministic", part.text, list(part.evidence_ids), None))
        else:
            kind = {"explanation": "deterministic", "statute": "deterministic",
                    "amendment": "deterministic"}.get(part.kind, part.kind)
            presentation = {"qualification": "qualifications", "amendment": "amendments",
                            "source_label": "explanation", "explanation": "explanation", "statute": "explanation"}[part.kind]
            items.append((presentation, kind, part.text, list(part.evidence_ids), None))

    explained_whole = {part.evidence_ids[0] for part in parts if part.kind == "explanation" and part.topic}
    qualified = [key for key in public.qualification_evidence_ids if key not in explained_whole]
    for item in items:
        if item[0] == "qualifications":
            qualified.extend(item[3])
    has_reservation_explanation = reservation and any(part.kind == "qualification" for part in parts)
    if has_reservation_explanation:
        summary = ("ಅನುಚ್ಛೇದ 334A ಪ್ರಕಾರ ಮೀಸಲಾತಿ ಜಾರಿಗೆ ಬರಲು ಕೆಲವು ಷರತ್ತುಗಳು ಪೂರ್ತಿಯಾಗಬೇಕು." if language == "kn" else
                   "Article 334A sets conditions that must be met before the reservation takes effect.")
        items.insert(0, ("answer", "deterministic", summary, list(dict.fromkeys(qualified)), None))
    elif intent == "comparison" and public.status in {"verified_lookup", "verified_excerpt"}:
        topics = [part for part in parts if part.topic]
        if len(topics) == 2:
            items = [item for item in items if item[1] != "unavailable" or public.status == "partial_verified_evidence"]
            items.insert(0, ("answer", "deterministic", ". ".join(part.topic for part in topics) + ".",
                             list(dict.fromkeys(key for part in topics for key in part.evidence_ids)), None))

    limited = (reservation and not has_reservation_explanation) or public.status in {
        "retrieval_unavailable", "no_relevant_evidence", "insufficient_verified_evidence", "unsupported_legal_domain",
        "clarification_required", "partial_verified_evidence", "provider_fallback",
    }
    if not items:
        raise ValueError("structured response requires a summary")
    summary_index = 0 if limited else next((i for i, item in enumerate(items)
                                            if item[1] in {"deterministic", "generated", "source_label"}), 0)
    summary_item = items.pop(summary_index)
    items.insert(0, ("answer", *summary_item[1:]))
    limits = list(dict.fromkeys(localized_limit(value, language) for value in public.coverage_limitations))
    if intent == "legal_scenario" and has_explanation and evidence and public.status in {
        "explained", "verified_lookup", "verified_excerpt", "provider_fallback",
    }:
        items.append(("situation", "notice",
                      "ಮೂಲಗಳು ಈ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದ ನಿಯಮವನ್ನು ತಿಳಿಸುತ್ತವೆ. ಅವು ನಿಮ್ಮ ಪ್ರಕರಣದ ಸಂಗತಿಗಳನ್ನು ನಿರ್ಧರಿಸುವುದಿಲ್ಲ."
                      if language == "kn" else
                      "The sources explain a rule relevant to the question. They do not determine the facts of an individual case.",
                      [], None))
    if intent == "practical_effect" and evidence and public.status in {"verified_lookup", "verified_excerpt", "partial_verified_evidence"}:
        items.append(("next_steps", "navigation",
                      "ಷರತ್ತುಗಳು ಮತ್ತು ಅನ್ವಯಿಸುವ ವ್ಯಾಪ್ತಿಗಾಗಿ ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ನೋಡಿ." if language == "kn" else
                      "Open the verified wording to check its conditions and scope.", list(evidence), None))

    claims = []
    claim_groups = defaultdict(list)
    section_evidence = defaultdict(list)
    for group, kind, content, ids, span in items:
        if group == "explanation" and intent == "comparison":
            group = "comparison"
        key = f"c{len(claims) + 1}"
        claims.append(ResponseClaim(id=key, kind=kind, text=content, evidence_ids=ids, support_span=span))
        claim_groups[group].append(key)
        section_evidence[group].extend(ids)
    if claim_projection is not None:
        claim_projection.extend(map(claim_content, claims))

    if len(articles) > 1 or intent in {"amendment", "significance", "reservation_conditions"}:
        section_evidence["constitutional_provisions"].extend(key for ids in articles.values() for key in ids)
    section_evidence["statutory_provisions"].extend(key for ids in statutes.values() for key in ids)
    section_evidence["amendments"].extend(key for ids in amendments.values() for key in ids)
    section_evidence["qualifications"].extend(qualified)
    section_evidence["official_quotations"].extend(evidence)
    sections = []
    for group in ("answer", "situation", "comparison", "explanation", "constitutional_provisions",
                  "statutory_provisions", "amendments", "qualifications", "next_steps",
                  "official_quotations", "official_references", "coverage", "clarification", "disclaimer"):
        ids = list(dict.fromkeys(section_evidence[group]))
        claim_ids = claim_groups[group]
        references = list(range(len(public.official_references))) if group == "official_references" else []
        # These three collections already have canonical top-level content.
        pointed_text = ({"coverage": limits, "clarification": public.clarification_question,
                         "disclaimer": public.disclaimer}.get(group))
        if ids or claim_ids or references or pointed_text:
            sections.append(ResponseSection(kind=group, title=TITLES[group][language == "kn"],
                                            evidence_ids=ids, claim_ids=claim_ids, reference_indices=references))

    return StructuredAwarenessResponse(
        status=public.status, language=language, question_intent=intent, summary_claim_id="c1",
        sections=sections, claims=claims, evidence=public.evidence, official_references=public.official_references,
        constitutional_articles=[ProvisionReference(document=doc, provision=ref, evidence_ids=ids)
                                 for (doc, ref), ids in articles.items()],
        statutory_provisions=[ProvisionReference(document=doc, provision=ref, evidence_ids=ids)
                             for (doc, ref), ids in statutes.items()],
        constitutional_amendments=[AmendmentReference(number=number, evidence_ids=ids) for number, ids in amendments.items()],
        coverage_limitations=limits, clarification_question=public.clarification_question, disclaimer=public.disclaimer,
        processing=Processing(elapsed_ms=public.processing_ms,
                              method="generated" if public.claims else "verified_sources" if evidence else "unavailable"),
    )
