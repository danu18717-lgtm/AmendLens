"""Deterministic routing and structured contract for the separate awareness endpoint."""
import asyncio
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from secrets import compare_digest
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from . import structured_awareness
from .contracts import AwarenessConversationRequest, Language, ScenarioRequest
from .conversation import analyze_conversation, clean, user_turns
from .awareness_context import amendment_support, extract_clause_excerpt, input_estimate, provider_context, verified_rows
from .awareness_grounding import (comparison_has_evidence, hostile, qualification, validate_claim,
                                  validate_conversational_claim, validate_conversational_summary)
from .awareness_routing import INJECTION
from .retrieval_lexical import AMENDMENT, ARTICLE
from .amendment_agent import NORMATIVE_JUDGE, extract_amendment_number, format_amendment_answer, lookup_amendment
from .awareness_language import normalized_request
from .awareness_models import EvidenceSource, OfficialReference, Status
from .awareness_routing import (ACTION, COMPARE, EXPLANATION, PRACTICAL, QUOTE, SIGNIFICANCE, TIMING,
                                article_root, reservation_context, route)
from .citation_validation import CitationOutcome, CitationValidation, CitationValidator, current_article_numbers
from .claim_verification import ClaimOutcome, ClaimVerifier, related_qualification
from .database import ROOT
from .emergency import emergency_message
from .input_language import input_language
from .kanglish import kannada_to_roman, language_preference
from .citizen_statutes import CONTEXT_GUIDE_TOPICS, guide_rows, guides_for
from .statute_glossary import normalize_statute_names
from .citizen_explanation import CitizenPart, citizen_parts, reservation_summary
from .llm_providers import HTTPProvider, Provider, ProviderError, Settings, wire
from .pii_redaction import minimal_history_context, redact_pii
from .retrieval import (
    ADVERSARIAL_BYPASS, CLARIFICATION, EBT_LIABILITY, EDUCATION_FEES, UNRELATED, VAGUE,
    material_clarification, statutory_domains,
)
from .retrieval_lexical import normalize
from .rights_overview import overview_targets
from .scenario_context import prepare_scenario_context
from .structured_awareness import (TITLES, Processing, ResponseClaim, ResponseSection,
                                   StructuredAwarenessResponse, build_structure)

DECLARED_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "status": {"type": "string", "enum": ["explained", "abstain"]},
        "language": {"type": "string", "enum": ["en", "kn"]},
        "claims": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "properties": {field: {"type": "string"} for field in ("text", "source_id", "excerpt")},
            "required": ["text", "source_id", "excerpt"],
        }},
    },
    "required": ["status", "language", "claims"],
}
CONVERSATIONAL_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "status": {"type": "string", "enum": ["explained", "abstain"]},
        "language": {"type": "string", "enum": ["en", "kn"]},
        "summary": {"type": "string"},
        "claims": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "properties": {field: {"type": "string"} for field in ("text", "source_id", "excerpt")},
            "required": ["text", "source_id", "excerpt"],
        }},
        "gap_note": {"type": "string"},
    },
    "required": ["status", "language", "summary", "claims", "gap_note"],
}
NORMALIZATION_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "intent": {"type": "string", "enum": ["legal_query", "clarification_needed", "unrelated"]},
        "search_query": {"type": "string"},
    },
    "required": ["intent", "search_query"],
}
NUMBERS = re.compile(r"\d+[a-z]{0,3}(?:\([a-z0-9]+\))*", re.I)
LINK = re.compile(r"\b[a-z][a-z0-9+.-]{1,20}\s*://|\bmailto:|\bwww\.|\b[a-z0-9-]+\.[a-z]{2,63}\b", re.I)
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]
DOMAIN_KEYS = frozenset(item["key"] for item in json.loads(
    (ROOT / "legal_domains.json").read_text(encoding="utf-8"))["domains"])
COPY = {
    "en": {
        "verified_lookup": "See the official wording below.",
        "verified_excerpt": "See the relevant official wording below.",
        "clarification_required": "A little more detail would help me find the right source.",
        "insufficient_verified_evidence": "I don't have verified legal text to answer this question.",
        "partial_verified_evidence": "I can answer part of this question from the verified sources. The rest needs more evidence.",
        "no_relevant_evidence": "I couldn't find a relevant constitutional or legal source for this question.",
        "unsupported_legal_domain": "I don't have verified legislation for this area of law.",
        "retrieval_unavailable": "Evidence retrieval is temporarily unavailable.",
        "provider_fallback": "I couldn't provide an explanation. You can still read the official wording below.",
        "disclaimer": "For legal awareness only. This is not legal advice.",
    },
    "kn": {
        "verified_lookup": "ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಕೆಳಗೆ ನೋಡಿ.",
        "verified_excerpt": "ಈ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದ ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಕೆಳಗೆ ನೋಡಿ.",
        "clarification_required": "ಸೂಕ್ತ ಮೂಲವನ್ನು ಹುಡುಕಲು ಇನ್ನಷ್ಟು ವಿವರ ಬೇಕು.",
        "insufficient_verified_evidence": "ಈ ಪ್ರಶ್ನೆಗೆ ಉತ್ತರ ನೀಡಲು ಬೇಕಾದ ಪರಿಶೀಲಿತ ಕಾನೂನು ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "partial_verified_evidence": "ಪರಿಶೀಲಿತ ಮೂಲಗಳಿಂದ ಪ್ರಶ್ನೆಯ ಒಂದು ಭಾಗಕ್ಕೆ ಉತ್ತರ ನೀಡಬಹುದು. ಉಳಿದ ಭಾಗಕ್ಕೆ ಇನ್ನಷ್ಟು ಸಾಕ್ಷ್ಯ ಬೇಕು.",
        "no_relevant_evidence": "ಈ ಪ್ರಶ್ನೆಗೆ ಸಂಬಂಧಿಸಿದ ಸಂವಿಧಾನ ಅಥವಾ ಕಾನೂನು ಮೂಲ ಸಿಗಲಿಲ್ಲ.",
        "unsupported_legal_domain": "ಈ ಕಾನೂನು ವಿಷಯಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಪರಿಶೀಲಿತ ಶಾಸನ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "retrieval_unavailable": "ಸಾಕ್ಷ್ಯ ಹುಡುಕಾಟ ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ.",
        "provider_fallback": "ವಿವರಣೆ ನೀಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಕೆಳಗೆ ಓದಬಹುದು.",
        "disclaimer": "ಕಾನೂನು ಅರಿವಿಗಾಗಿ ಮಾತ್ರ. ಇದು ಕಾನೂನು ಸಲಹೆಯಲ್ಲ.",
    },
}


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Text
    source_id: Text
    excerpt: Text


class Generated(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["explained", "abstain"]
    language: Language
    claims: list[Claim] = Field(max_length=5)


class ConversationalGenerated(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["explained", "abstain"]
    language: Language
    summary: str = Field(max_length=1200)
    claims: list[Claim] = Field(max_length=6)
    gap_note: str = Field(default="", max_length=600)


class QueryNormalization(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Literal["legal_query", "clarification_needed", "unrelated"]
    search_query: str = Field(default="", max_length=200)


class TokenUsage(BaseModel):
    input_tokens: int | None
    output_tokens: int | None


class AwarenessResponse(BaseModel):
    status: Status
    language: Language
    response_script: Literal["en", "kn", "kn-Latn"] | None = None
    answer_text: str
    legal_domains: list[str]
    evidence_ids: list[str]
    evidence: list[EvidenceSource]
    constitutional_articles: list[str]
    amendment_references: list[int]
    coverage_limitations: list[str]
    clarification_question: str | None
    disclaimer: str
    claims: list[Claim] = Field(default_factory=list)
    token_usage: TokenUsage | None = None
    estimated_generation_cost_usd: Decimal | None = None
    processing_ms: float
    official_references: list[OfficialReference] = Field(default_factory=list)
    qualification_evidence_ids: list[str] = Field(default_factory=list)


@dataclass
class Diagnostics:
    provider: str | None = None
    model: str | None = None
    reason: str = "deterministic"
    attempts: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_usd: Decimal | None = None
    estimated_input_tokens: int | None = None
    full_input_tokens: int | None = None
    routing_ms: float = 0
    prompt_ms: float = 0
    validation_ms: float = 0
    normalization_ms: float = 0
    explanation_ms: float = 0
    formatting_ms: float = 0
    structure_ms: float = 0
    citation_validation: CitationValidation | None = None
    citation_validation_ms: float = 0
    claim_verification_ms: float = 0
    claim_outcomes: tuple[str, ...] = ()
    relationship_validation_ms: float = 0
    rejected_claims: int = 0
    safe_delivery_ms: float = 0
    recovered_mixed: bool = False


class TokenBudget:
    """Per-worker UTC-day reservation. Unknown usage remains reserved."""

    def __init__(self, settings):
        self.settings = settings
        self.used: dict = {}
        self.requests: dict = {}
        self.spend: dict = {}
        self.lock = Lock()

    def reserve(self, amount, cost):
        today = datetime.now(timezone.utc).date()
        with self.lock:
            if self.used.get(today, 0) + amount > self.settings.daily_tokens:
                return None, "daily_budget_exhausted"
            if self.requests.get(today, 0) >= self.settings.daily_requests:
                return None, "daily_request_limit"
            if self.settings.daily_usd is not None and self.spend.get(today, 0) + cost > self.settings.daily_usd:
                return None, "daily_spend_limit"
            self.used = {today: self.used.get(today, 0) + amount}
            self.requests = {today: self.requests.get(today, 0) + 1}
            self.spend = {today: self.spend.get(today, 0) + cost}
            return today, None

    def settle(self, day, reservation, actual, reserved_cost, actual_cost):
        with self.lock:
            if day in self.used:
                self.used[day] += actual - reservation
                self.spend[day] += actual_cost - reserved_cost


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse_generation(text, language):
    result = Generated.model_validate(json.loads(text, object_pairs_hook=strict_object), strict=True)
    if result.language != language or (result.status == "explained") != bool(result.claims):
        raise ValueError("inconsistent generation")
    return result


def parse_conversational_generation(text, language):
    result = ConversationalGenerated.model_validate(json.loads(text, object_pairs_hook=strict_object), strict=True)
    if result.language != language or (result.status == "explained" and not result.claims):
        raise ValueError("inconsistent conversational generation")
    if result.status == "abstain" and result.claims:
        raise ValueError("abstain must not return claims")
    return result


def validate_generated_claim(claim, language, sources):
    source = sources.get(claim.source_id)
    if source is None or claim.excerpt not in source.excerpt:
        raise ValueError("unverified evidence reference")
    allowed = normalize(f"{source.provision} {source.amendment or ''} {claim.excerpt}")
    if (any(key in claim.text for key in sources) or LINK.search(normalize(claim.text))
            or not set(NUMBERS.findall(normalize(claim.text))) <= set(NUMBERS.findall(allowed))):
        raise ValueError("generated identifier outside source")
    validate_claim(claim, source, language)


def validate_generation(text, language, sources, required_ids=()):
    result = parse_generation(text, language)
    if result.claims and not set(required_ids) <= {claim.source_id for claim in result.claims}:
        raise ValueError("required source or qualification not addressed")
    for claim in result.claims:
        validate_generated_claim(claim, language, sources)
    return result


def pilot_template(state, text, rows, expanded, reservation):
    if reservation or (state != "explain" and not (expanded and state == "verified_lookup")):
        return None
    if hostile(text):
        return None
    if state == "explain":
        return "constitutional"
    text = normalize(text)
    if not (EXPLANATION.search(text) or SIGNIFICANCE.search(text)) or any(
        pattern.search(text) for pattern in (ACTION, QUOTE, TIMING, PRACTICAL)
    ):
        return None
    if COMPARE.search(text) and len(rows) >= 2 and all(row["verification"] == "indexed_verified_edition" for row in rows):
        return "comparison"
    if any(row["verification"] in {"reviewed_mapping", "archived_original_act"} for row in rows):
        return "amendment"
    return None


def independent_rows(rows):
    """Isolate disagreements about current text without comparing historical notes to it."""
    identities = {}
    conflicts = set()
    for row in rows:
        if row["verification"] not in {"indexed_verified_edition", "verified_provision"}:
            continue
        identity = row["document"], row["provision"], row["kind"], row["language"]
        excerpt = " ".join(row["excerpt"].split())
        if identities.setdefault(identity, excerpt) != excerpt:
            provision = article_root(row["provision"]) if row["document"] == "constitution-en" else row["provision"]
            conflicts.add((row["document"], provision))
    if not conflicts:
        return rows, False
    return [row for row in rows if row["verification"] in {"reviewed_mapping", "archived_original_act"}
            or (row["document"], article_root(row["provision"]) if row["document"] == "constitution-en"
                else row["provision"]) not in conflicts], True


class Awareness:
    def __init__(self, settings: Settings, provider: Provider | None = None):
        self.settings = settings
        self.provider = provider
        self.budget = TokenBudget(settings)
        self.in_flight = {}

    def is_conversational(self) -> bool:
        return self.settings.provider == "groq"

    def availability(self, token):
        if self.provider is not None:
            return None
        settings = self.settings
        if settings.provider == "disabled":
            return "provider_disabled"
        if not settings.api_key:
            return "missing_credentials"
        if settings.provider == "groq":
            if settings.pilot_token and (not token or not compare_digest(
                token.encode(), settings.pilot_token.get_secret_value().encode()
            )):
                return "pilot_not_authorized"
            return None
        if not settings.allow_billable:
            return "billable_usage_disabled"
        if not settings.pilot_token or not token or not compare_digest(
            token.encode(), settings.pilot_token.get_secret_value().encode()
        ):
            return "pilot_not_authorized"
        if settings.daily_usd is None:
            return "spend_limit_required"
        return None

    async def deliver(self, request, result, corpus, token=None, *, prepared=None, structured=False,
                      raw_question=None, history_context=()):
        started = perf_counter()
        validator = CitationValidator(corpus.evidence_by_id if corpus is not None else {})
        try:
            return await self.explain(request, result, corpus.awareness_evidence if corpus is not None else (), token,
                                      prepared=prepared, structured=structured, validator=validator,
                                      relationships=corpus.relationships if corpus is not None else {},
                                      inactive_units=corpus.inactive_constitution_units if corpus is not None else frozenset(),
                                      official_keys=corpus.official_reference_keys if corpus is not None else frozenset(),
                                      qualification_children=corpus.qualification_children if corpus is not None else None,
                                      raw_question=raw_question, history_context=history_context)
        except (KeyError, ValidationError):
            # Missing or malformed source fields can prevent answer construction.
            public, projected = self.citation_fallback(request.language, request.text, started, structured)
            diag = Diagnostics(citation_validation=CitationValidation(
                CitationOutcome.INVALID, ("malformed_answer_data",)))
            return (projected if structured else public), diag

    async def explain(self, request, result, corpus, token=None, *, prepared=None, structured=False,
                      validator=None, relationships=None, inactive_units=frozenset(), official_keys=frozenset(),
                      qualification_children=None, raw_question=None, history_context=()):
        started = perf_counter()
        original = request
        request = prepared if prepared is not None else normalized_request(original)
        normalized_at = perf_counter()
        safety_start = perf_counter()
        if (INJECTION.search(original.text) or INJECTION.search(request.text)) and not result.get("evidence"):
            msg = (
                "I cannot invent laws or provide false legal citations. If you explain your situation, "
                "I can help identify genuine legal provisions that may apply."
                if request.language == "en"
                else "ನಾನು ಕಾನೂನುಗಳನ್ನು ಸೃಷ್ಟಿಸಲು ಅಥವಾ ಸುಳ್ಳು ಉಲ್ಲೇಖಗಳನ್ನು ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ. ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯನ್ನು ವಿವರಿಸಿದರೆ, ಅನ್ವಯವಾಗುವ ನಿಜವಾದ ಕಾನೂನು ವಿಧಿಗಳನ್ನು ಗುರುತಿಸಲು ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ."
            )
            public, projected = self.citation_fallback(request.language, request.text, started, structured)
            target = projected if structured else public
            return target.model_copy(update={"status": "insufficient_verified_evidence", "answer_text": msg}), Diagnostics(reason="fabrication_refused")
        if re.search(
            r"^(?!.*\b(?:defective|damaged|broken|refund|warranty|consumer|seller\s+refused)\b)"
            r".*(?:\brecommend\b.{0,40}\b(?:laptop|phone|mobile|tv|camera|bike|car|headphones?)\b"
            r"|\bbest\s+(?:gaming\s+)?(?:laptop|phone|mobile|tv)\s+under\b"
            r"|ಲ್ಯಾಪ್‌ಟಾಪ್\s+ಶಿಫಾರಸು|ಫೋನ್\s+ಶಿಫಾರಸು)",
            original.text,
            re.I,
        ):
            msg = (
                "I'm AmendLens, an assistant focused on Indian laws, constitutional rights, and legal awareness. "
                "I can help with consumer rights, warranty disputes, or defective product purchases, but I do not provide general shopping recommendations."
                if request.language == "en"
                else "ನಾನು AmendLens, ಭಾರತೀಯ ಕಾನೂನುಗಳು, ಸಾಂವಿಧಾನಿಕ ಹಕ್ಕುಗಳು ಮತ್ತು ಕಾನೂನು ಅರಿವಿನ ಮೇಲೆ ಕೇಂದ್ರೀಕರಿಸಿದ ಸಹಾಯಕ. ದೋಷಪೂರಿತ ವಸ್ತುಗಳು ಅಥವಾ ಗ್ರಾಹಕ ಹಕ್ಕುಗಳ ವಿವಾದಗಳಲ್ಲಿ ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ, ಆದರೆ ಸಾಮಾನ್ಯ ಖರೀದಿ ಶಿಫಾರಸುಗಳನ್ನು ನೀಡುವುದಿಲ್ಲ."
            )
            public, projected = self.citation_fallback(request.language, request.text, started, structured)
            target = projected if structured else public
            return target.model_copy(update={"status": "no_relevant_evidence", "answer_text": msg}), Diagnostics(reason="out_of_domain")
        if corpus and not result.get("references") and not AMENDMENT.search(normalize(request.text)):
            const_provs = {normalize(e.provision).split("(")[0] for e in corpus if e.document == "constitution-en"}
            req_arts = [a.upper() for a in ARTICLE.findall(normalize(request.text))]
            missing_arts = [a for a in req_arts if normalize(a) not in const_provs and a.lower() not in inactive_units]
            if missing_arts and not result.get("evidence"):
                art = missing_arts[0]
                hint = " Did you mean Article 21 or Article 21A?" if art.startswith("21") else ""
                msg = (
                    f"There is no Article {art} in the verified edition of the Indian Constitution.{hint}"
                    if request.language == "en"
                    else f"ಭಾರತೀಯ ಸಂವಿಧಾನದ ಪರಿಶೀಲಿತ ಆವೃತ್ತಿಯಲ್ಲಿ ಅನುಚ್ಛೇದ {art} ಇಲ್ಲ."
                )
                public, projected = self.citation_fallback(request.language, request.text, started, structured)
                target = projected if structured else public
                return target.model_copy(update={"status": "insufficient_verified_evidence", "answer_text": msg}), Diagnostics(reason="nonexistent_article")
        if not result.get("evidence") and (amend_num := extract_amendment_number(request.text)) is not None:
            info = lookup_amendment(amend_num)
            msg = format_amendment_answer(info, amend_num, request.language, normative=bool(NORMATIVE_JUDGE.search(request.text)))
            public, projected = self.citation_fallback(request.language, request.text, started, structured)
            st = "verified_lookup" if info is not None else "insufficient_verified_evidence"
            if structured:
                from .structured_awareness import AnswerSection
                return projected.model_copy(update={
                    "status": st,
                    "sections": [AnswerSection(id="answer", title="Answer" if request.language == "en" else "ಉತ್ತರ", body=msg)],
                }), Diagnostics(reason="amendment_agent")
            return public.model_copy(update={"status": st, "answer_text": msg}), Diagnostics(reason="amendment_agent")
        rejected_sources = set()
        incoming = result["evidence"]
        if validator is not None:
            trusted_rows = []
            for row in incoming:
                if (row.get("verification") == "indexed_verified_edition"
                        and (row.get("version"), row.get("provision")) in inactive_units):
                    continue
                if error := validator.row_error(row):
                    rejected_sources.add(error)
                else:
                    trusted_rows.append(row)
            incoming = trusted_rows
            result = {
                **result,
                "clarification_question": ((material_clarification(request.text, request.language) or CLARIFICATION[request.language])
                                           if result.get("status") == "clarification_required" else None),
                # Retrieval coverage is recalculated by routing and static copy.
                # Never pass arbitrary diagnostic strings into citizen-facing fields.
                "coverage_limitations": [],
                "references": [
                    {"title": row["title"], "official_url": row["official_url"]}
                    for row in result.get("references", ())
                    if (row.get("title"), row.get("official_url")) in official_keys
                ],
            }
        sanitization_ms = (perf_counter() - safety_start) * 1000
        result = {**result, "evidence": list(verified_rows(incoming))}
        relationship_timings = []
        state, rows, gaps, clarification = route(
            request, result, corpus, relationships, relationship_timings, inactive_units=inactive_units)
        rows, reservation_gaps, reservation = reservation_context(request, rows, corpus)
        gaps.extend(reservation_gaps)
        linked = amendment_support(rows, corpus) if any(row["verification"] == "reviewed_mapping" for row in rows) else {}
        if linked:
            selected = {row["id"] for row in rows}
            rows.extend(row for key, row in linked.items() if key not in selected)
        rows = list(verified_rows(rows))
        safety_start = perf_counter()
        if validator is not None:
            if qualification_children:
                selected = {row["id"] for row in rows}
                attached = {}
                for row in rows:
                    if row["verification"] != "indexed_verified_edition":
                        continue
                    for child in qualification_children.get((row["document"], row["version"], row["provision"]), ()):
                        if child.id not in selected and child.excerpt not in row["excerpt"]:
                            attached[child.id] = asdict(child)
                rows.extend(attached.values())
            rows, conflict = independent_rows(rows)
            if conflict:
                gaps.append("The available sources disagree on part of this question. That part has been left out."
                            if request.language == "en" else
                            "ಈ ಪ್ರಶ್ನೆಯ ಒಂದು ಭಾಗಕ್ಕೆ ಮೂಲಗಳಲ್ಲಿ ಬೇರೆ ಬೇರೆ ಪಠ್ಯವಿದೆ. ಆ ಭಾಗವನ್ನು ಉತ್ತರದಲ್ಲಿ ಬಿಟ್ಟಿದ್ದೇವೆ.")
            if rejected_sources:
                gaps.append(self.claim_limit(request.language))
            if conflict or rejected_sources:
                if state not in {"clarification_required", "no_relevant_evidence", "unsupported_legal_domain",
                                 "retrieval_unavailable"}:
                    state = "partial_verified_evidence" if rows else "insufficient_verified_evidence"
        sanitization_ms += (perf_counter() - safety_start) * 1000
        sources = [EvidenceSource.model_validate(item) for item in rows]
        diag = Diagnostics()
        diag.normalization_ms = (normalized_at - started) * 1000
        claims = []
        required = ()
        generated_sources = {}
        generated_summary = None
        generated_gap = None
        conversational = self.is_conversational()
        normalized_text = normalize(request.text)
        comparison_gap = (
            "Verified evidence is missing for part of this comparison." if request.language == "en"
            else "ಈ ಹೋಲಿಕೆಯ ಒಂದು ಭಾಗಕ್ಕೆ ಪರಿಶೀಲಿತ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ."
        )
        incomplete_comparison = bool(
            sources and state in {"verified_lookup", "verified_excerpt", "explain", "partial_verified_evidence"}
            and not comparison_has_evidence(normalized_text, sources)
        )
        if incomplete_comparison:
            if not gaps:
                gaps.append(comparison_gap)
            state = "partial_verified_evidence"
        use_context_guide = len(rows) == 1 and any(
            guide.topic in CONTEXT_GUIDE_TOPICS and guide_rows(guide, rows, dict.get)
            for guide in guides_for(normalized_text)
        )
        only_fraud_provisions = EBT_LIABILITY.search(normalized_text) and all(
            (row["document"], row["provision"]) in {
                ("bharatiya-nyaya-sanhita-2023", "Section 318"),
                ("information-technology-act-2000", "Section 66D"),
            } for row in rows
        )
        eligible_conversational = conversational and not (
            use_context_guide or only_fraud_provisions or incomplete_comparison
        ) and bool(rows) and state in {
            "explain", "verified_lookup", "verified_excerpt", "partial_verified_evidence"
        }
        template = None if conversational or incomplete_comparison else pilot_template(
            state, request.text, rows, self.settings.expanded_templates, reservation)
        if template and (hostile(original.text) or prepare_scenario_context(request.text, request.language).possible_issues):
            template = None
        diag.routing_ms = (perf_counter() - normalized_at) * 1000
        def _ai_unavailable_notice(lang: str) -> str:
            return (
                "ಈ ವಿನಂತಿಗೆ AI ವಿವರಣೆ ಲಭ್ಯವಾಗಲಿಲ್ಲ; ಪರಿಶೀಲಿತ ಕಾನೂನು ಸಾರಾಂಶ ಮತ್ತು ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ತೋರಿಸಲಾಗಿದೆ."
                if lang == "kn" else
                "Live AI explanation was unavailable for this request; showing the verified deterministic legal summary and official wording."
            )

        def _has_verified_deterministic(target_state: str) -> bool:
            det_parts = citizen_parts(
                request.language, request.text, rows, target_state,
                COPY[request.language][target_state], reservation, relationships=relationships,
            )
            return any(part.kind in {"explanation", "statute", "amendment", "qualification"} for part in det_parts)

        pre_gen_state = "verified_lookup" if state == "explain" else state
        if eligible_conversational and hostile(original.text):
            diag.reason = "pilot_scope_unsupported"
            if state == "explain":
                state = "verified_lookup" if rows else "insufficient_verified_evidence"
        elif eligible_conversational and (reason := self.availability(token)):
            diag.reason = reason
            if _has_verified_deterministic(pre_gen_state):
                state = pre_gen_state
                gaps.append(_ai_unavailable_notice(request.language))
            else:
                state = "provider_fallback"
        elif eligible_conversational:
            prompt_start = perf_counter()
            is_amendment_lookup = any(row["verification"] == "reviewed_mapping" for row in rows) and not COMPARE.search(
                normalize(request.text)
            )
            is_rights_overview = bool(overview_targets(normalize(request.text)))
            selected_rows = []
            seen_ids = set()
            max_rows = 8 if (reservation or is_amendment_lookup) else 4
            has_173_174_pair = (
                any(r.get("provision") == "Section 173" for r in rows)
                and any(r.get("provision") == "Section 174" for r in rows)
            )
            for row in rows:
                if row["id"] in seen_ids:
                    continue
                if (len(selected_rows) < 3 or row["verification"] in {"reviewed_mapping", "archived_original_act"}
                        or row["kind"] in {"proviso", "explanation"}
                        or (has_173_174_pair and row.get("provision") in {"Section 173", "Section 174"})
                        or (reservation and row["document"] == "constitution-en" and row["provision"].startswith("334A("))):
                    selected_rows.append(row)
                    seen_ids.add(row["id"])
                if len(selected_rows) >= max_rows:
                    break
            headings = {row["id"]: row.get("heading", "") for row in selected_rows}
            allowed = {row["id"]: EvidenceSource.model_validate(row) for row in selected_rows}
            present_articles = {
                (source.document, source.version, article_root(source.provision))
                for source in allowed.values() if source.document == "constitution-en"
            }
            required = sorted(
                key for key, source in allowed.items()
                if source.verification in {"reviewed_mapping", "archived_original_act"}
                or (source.kind in {"proviso", "explanation"}
                    and (source.document, source.version, article_root(source.provision)) in present_articles)
                or (reservation and source.document == "constitution-en" and source.provision.startswith("334A("))
                or (COMPARE.search(normalize(request.text)) and source.verification == "indexed_verified_edition")
            )[:5]
            question_text = redact_pii(raw_question or original.text)

            def _outbound_excerpt(src, char_cap: int = 1200):
                if src.verification == "verified_provision" and len(src.excerpt) > char_cap:
                    return extract_clause_excerpt(src.excerpt, question_text, max_chars=char_cap)
                return src.excerpt

            def _constitution_part(src):
                if src.document != "constitution-en":
                    return None
                root = article_root(src.provision)
                num = int(m[0]) if (m := re.match(r"^\d+", root)) else None
                if num is None:
                    return None
                if 12 <= num <= 35:
                    return "Part III: Fundamental Right"
                if 36 <= num <= 51:
                    return "Part IV: Directive Principle of State Policy"
                return None

            packet = {
                "language": request.language,
                "question": question_text,
                "evidence": [
                    {
                        "id": source.id,
                        "title": source.title,
                        "provision": source.provision,
                        "kind": source.kind,
                        "excerpt": _outbound_excerpt(source),
                        "language": source.language,
                        **({"part": part_label} if (part_label := _constitution_part(source)) else {}),
                        **({"amendment": source.amendment} if source.amendment is not None else {}),
                        **({"effective_date": source.effective_date} if source.effective_date else {}),
                    }
                    for source in allowed.values()
                ],
            }
            if history_context:
                packet["context"] = list(history_context)
            if gaps:
                packet["coverage_limitations"] = list(dict.fromkeys(gaps))
            if required:
                packet["required_ids"] = required
            provider_name = self.provider.name if self.provider else self.settings.provider
            diag.full_input_tokens = input_estimate(provider_name, packet, CONVERSATIONAL_SCHEMA)
            if diag.full_input_tokens > 2800 and not (reservation or is_amendment_lookup):
                packet["evidence"] = [
                    {**item, "excerpt": _outbound_excerpt(allowed[item["id"]], char_cap=850)}
                    for item in packet["evidence"]
                ]
                diag.estimated_input_tokens = input_estimate(provider_name, packet, CONVERSATIONAL_SCHEMA)
            else:
                diag.estimated_input_tokens = diag.full_input_tokens
            diag.prompt_ms = (perf_counter() - prompt_start) * 1000
            if diag.estimated_input_tokens > self.settings.max_input:
                diag.reason = "input_budget_exceeded"
            elif not allowed or any("\ufffd" in source.excerpt or hostile(source.excerpt) for source in allowed.values()):
                diag.reason = "pilot_scope_unsupported"
            else:
                generated_sources = allowed
                claims, generated_summary, generated_gap, diag = await self.generate_conversational_once(
                    packet, allowed, headings, diag
                )
                if claims and validator is not None:
                    verified_claims = []
                    for claim in claims:
                        record = validator.records.get(claim.source_id)
                        source = allowed.get(claim.source_id)
                        if (record is not None and source is not None
                                and source.excerpt == record.excerpt and claim.excerpt in record.excerpt):
                            verified_claims.append(claim)
                        else:
                            diag.rejected_claims += 1
                    claims = verified_claims
                if claims and required:
                    recognized = {claim.source_id for claim in claims}
                    for key in set(required) - recognized:
                        req_source = allowed[key]
                        if req_source.kind in {"proviso", "explanation"}:
                            claims = [claim for claim in claims if not related_qualification(
                                allowed[claim.source_id], req_source)]
                if claims and not comparison_has_evidence(normalized_text, [allowed[claim.source_id] for claim in claims]):
                    claims = []
                    generated_summary = None
                    generated_gap = None
                    gaps.append(comparison_gap)
                if claims and generated_summary:
                    try:
                        validate_conversational_summary(
                            generated_summary, [allowed[claim.source_id] for claim in claims],
                            request.language, headings,
                        )
                    except ValueError:
                        generated_summary = None
                if generated_gap:
                    try:
                        validate_conversational_summary(
                            generated_gap, list(allowed.values()), request.language, headings,
                        )
                    except ValueError:
                        generated_gap = None
            is_bnss_assault = (
                any(s.document == "bharatiya-nagarik-suraksha-sanhita-2023" for s in allowed.values())
                and any(s.provision in {"Section 114", "Section 115", "Section 116"} for s in allowed.values())
            )
            if (is_amendment_lookup or is_rights_overview or reservation or is_bnss_assault) and (
                not claims or diag.rejected_claims > 0 or generated_summary is None
            ):
                # Deterministic amendment, reservation, assault, and rights-overview guides are
                # verified; prefer them cleanly without unsupported prose or contradictory notices.
                claims = []
                generated_summary = None
            if claims:
                if generated_gap:
                    gaps.append(generated_gap)
                if diag.rejected_claims:
                    gaps.append(self.claim_limit(request.language))
                state = "partial_verified_evidence" if (gaps or diag.rejected_claims) else "explained"
            elif _has_verified_deterministic(pre_gen_state):
                state = pre_gen_state
                if diag.reason not in {"deterministic", "explained"} or diag.rejected_claims > 0:
                    gaps.append(_ai_unavailable_notice(request.language))
            else:
                state = "provider_fallback"
        elif template and (reason := self.availability(token)):
            diag.reason = reason
            if state == "explain":
                state = "provider_fallback"
        elif template:
            prompt_start = perf_counter()
            constitutional = [row for row in rows if row["document"] == "constitution-en"
                              and (row["verification"] == "indexed_verified_edition" or template == "amendment")]
            current = linked if template == "amendment" else {}
            indexed = [row for row in constitutional if row["verification"] == "indexed_verified_edition"]
            context = provider_context([*indexed, *current.values()], corpus)
            context.update(current)
            context.update({row["id"]: row for row in constitutional
                            if template == "comparison" or row["verification"] != "indexed_verified_edition"})
            # Only verified constitutional wording travels externally. The scenario never does.
            allowed = {key: EvidenceSource.model_validate(row) for key, row in context.items()}
            selected_ids = {row["id"] for row in constitutional}
            required = sorted(key for key, source in allowed.items() if qualification(source)
                              or (template == "comparison" and key in selected_ids)
                              or key in current or source.verification in {"reviewed_mapping", "archived_original_act"})
            packet = {"language": request.language,
                      "evidence": [{key: getattr(source, key) for key in ("id", "excerpt", "language")}
                                   for source in allowed.values()]}
            if template != "constitutional":
                packet["template"] = template
            if required:
                packet["required_ids"] = required
            provider_name = self.provider.name if self.provider else self.settings.provider
            diag.full_input_tokens = input_estimate(provider_name, {
                "language": request.language, "evidence": [
                    {key: row[key] for key in ("id", "excerpt", "language")} for row in constitutional
                ],
            }, DECLARED_SCHEMA)
            diag.estimated_input_tokens = input_estimate(provider_name, packet, DECLARED_SCHEMA, versioned=True)
            diag.prompt_ms = (perf_counter() - prompt_start) * 1000
            if diag.estimated_input_tokens > self.settings.max_input:
                diag.reason = "input_budget_exceeded"
            elif (not allowed or len(required) > 5 or any(
                "�" in source.excerpt or hostile(source.excerpt) or
                (source.id in required and len(source.excerpt.strip()) > 1200)
                for source in allowed.values()
            )):
                diag.reason = "pilot_scope_unsupported"
            else:
                generated_sources = allowed
                claims, diag = await self.generate_once(packet, allowed, diag)
                if validator is None and claims and not set(required) <= {claim.source_id for claim in claims}:
                    claims = []
                    diag.reason = "invalid_structured_output"
            wanted = {claim.source_id for claim in claims}
            wanted.update(key for key, source in allowed.items() if qualification(source) and not hostile(source.excerpt))
            returned = {source.id for source in sources}
            for key, source in allowed.items():
                if key in wanted - returned:
                    rows.append(context[key])
                    sources.append(source)
            state = "explained" if claims else "provider_fallback"
        elif state == "explain":
            state = "verified_lookup" if rows else "insufficient_verified_evidence"
        language = request.language
        format_start = perf_counter()
        outcomes = []
        verification_ms = 0.0
        if validator is not None and not conversational and (claims or diag.rejected_claims):
            verify_start = perf_counter()
            verifier = ClaimVerifier(validator.records, language)
            checked = [(claim, verifier.check_generated(claim, generated_sources)) for claim in claims]
            outcomes.extend(outcome for _, outcome in checked)
            claims = [claim for claim, outcome in checked if outcome == ClaimOutcome.SUPPORTED]
            recognized = {claim.source_id for claim in claims}
            for key in set(required) - recognized:
                required_source = generated_sources[key]
                claims = [claim for claim in claims if not related_qualification(
                    generated_sources[claim.source_id], required_source)]
            if len(claims) != len(checked) or diag.rejected_claims:
                state = "partial_verified_evidence" if claims else "provider_fallback"
                diag.reason = "claim_verification_fallback"
                diag.recovered_mixed = bool(claims)
                gaps.append(self.claim_limit(language))
            verification_ms = (perf_counter() - verify_start) * 1000
            if diag.recovered_mixed:
                sanitization_ms += verification_ms
        if claims and conversational:
            parts = []
            if reservation:
                parts.append(reservation_summary(rows, language))
            elif generated_summary:
                parts.append(CitizenPart(
                    generated_summary, "explanation",
                    tuple(dict.fromkeys(claim.source_id for claim in claims)), topic="summary",
                ))
        else:
            parts = [] if claims else citizen_parts(
                language, request.text, rows, state, COPY[language][state], reservation, relationships=relationships)
        if validator is not None and parts and not (claims and conversational and not reservation):
            verify_start = perf_counter()
            verifier = ClaimVerifier(validator.records, language, relationships)
            selected = {row["id"] for row in rows}
            checked_parts = []
            for part in parts:
                if part.kind == "amendment":
                    relationship_start = perf_counter()
                    checked_parts.append(verifier.check_part(part, selected))
                    relationship_timings.append((perf_counter() - relationship_start) * 1000)
                else:
                    checked_parts.append(verifier.check_part(part, selected))
            outcomes.extend(outcome for outcome, _ in checked_parts)
            parts = [part for _, part in checked_parts if part is not None]
            if any(part is None for _, part in checked_parts):
                limit = self.claim_limit(language)
                gaps.append(limit)
                if not any(part.kind not in {"notice", "source_language"} for part in parts):
                    parts.insert(0, CitizenPart(limit, "notice"))
            verification_ms += (perf_counter() - verify_start) * 1000
        diag.claim_verification_ms = verification_ms
        diag.claim_outcomes = tuple(outcome.value for outcome in outcomes)
        diag.relationship_validation_ms = sum(relationship_timings)
        prepared_at = perf_counter()
        diag.explanation_ms = (prepared_at - format_start) * 1000
        # Structured cards consume the parts and verified sources directly.
        articles, amendments, domains, content = set(), set(), set(), ""
        if not structured:
            articles = current_article_numbers(sources)
            for source in sources:
                if source.amendment is not None:
                    amendments.add(source.amendment)
            domains = {item["key"] for item in result.get("classifier_predictions", [])
                       if isinstance(item.get("key"), str) and item["key"] in DOMAIN_KEYS}
            generated_label = ("AI explanation based on the cited sources" if language == "en" else
                               "ಉಲ್ಲೇಖಿತ ಇಂಗ್ಲಿಷ್ ಮೂಲಗಳ ಆಧಾರದ ಮೇಲೆ AI ವಿವರಣೆ. ಇದು ಅಧಿಕೃತ ಅನುವಾದವಲ್ಲ.")
            if claims:
                lines = [generated_label]
                if generated_summary and not reservation:
                    lines.append(generated_summary)
                lines.extend(claim.text for claim in claims)
                content = "\n".join(lines)
            else:
                content = "\n\n".join(part.text for part in parts)
        if validator is not None and not structured and language == "kn" and any(
                source.document == "constitution-en" and source.language == "en" for source in sources):
            gaps.append("ಉಲ್ಲೇಖಗಳು ಅಧಿಕೃತ ಇಂಗ್ಲಿಷ್ ಮೂಲಪಾಠದಿಂದ ಬಂದಿವೆ. ಕನ್ನಡ ಸಂವಿಧಾನದ ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಇಲ್ಲಿ ಹುಡುಕಲು ಸಾಧ್ಯವಿಲ್ಲ.")
        public = AwarenessResponse(
            status=state, language=language,
            answer_text=content,
            legal_domains=sorted(domains),
            evidence_ids=[source.id for source in sources], evidence=sources,
            constitutional_articles=sorted(articles), amendment_references=sorted(amendments),
            coverage_limitations=list(dict.fromkeys([*result.get("coverage_limitations", []), *gaps])),
            clarification_question=clarification, disclaimer=COPY[language]["disclaimer"],
            claims=claims,
            token_usage=TokenUsage(input_tokens=diag.input_tokens, output_tokens=diag.output_tokens)
            if diag.input_tokens is not None or diag.output_tokens is not None else None,
            estimated_generation_cost_usd=diag.estimated_usd,
            processing_ms=round((perf_counter() - started) * 1000, 2),
            official_references=[OfficialReference.model_validate(row) for row in result.get("references", [])],
            qualification_evidence_ids=[source.id for source in sources if qualification(source)],
        )
        diag.formatting_ms = (perf_counter() - prepared_at) * 1000
        projected = None
        claim_projection = []
        if structured:
            structure_start = perf_counter()
            try:
                projected = build_structure(public, parts, request.text, reservation, claim_projection)
            except (ValueError, KeyError):
                if validator is None:
                    raise
            diag.structure_ms = (perf_counter() - structure_start) * 1000
        if validator is not None:
            validation_start = perf_counter()
            row_headings = {row["id"]: row.get("heading", "") for row in rows}
            diag.citation_validation = (
                CitationValidation(CitationOutcome.INVALID, ("projection_failed",))
                if structured and projected is None else validator.validate(
                    public, parts, rows, generated_sources, projected, claim_projection,
                    conversational=conversational, headings=row_headings)
            )
            diag.citation_validation_ms = (perf_counter() - validation_start) * 1000
            sanitization_ms += diag.citation_validation.publication_ms
            if diag.citation_validation.defects:
                recovery_start = perf_counter()
                recovered = None
                if structured and sources and all(
                    defect.startswith("project") or defect == "broken_citation_links"
                    for defect in diag.citation_validation.defects
                ):
                    # Rebuild from accepted content, then apply the same release checks.
                    notice = self.claim_limit(language)
                    safe_parts = [CitizenPart(notice, "notice"), *parts]
                    candidate = public.model_copy(update={
                        "status": "partial_verified_evidence", "coverage_limitations": [notice],
                        "clarification_question": None,
                    })
                    try:
                        safe_projection = []
                        replacement = structured_awareness.build_structure(
                            candidate, safe_parts, request.text, False, safe_projection)
                        if not validator.validate(candidate, safe_parts, rows, generated_sources,
                                                  replacement, safe_projection).defects:
                            recovered = candidate, replacement
                    except (ValueError, KeyError):
                        pass
                public, projected = recovered or self.citation_fallback(language, request.text, started, structured)
                sanitization_ms += (perf_counter() - recovery_start) * 1000
            elif rejected_sources:
                diag.citation_validation = CitationValidation(
                    CitationOutcome.PARTIALLY_VALID if sources else CitationOutcome.INVALID,
                    tuple(sorted(rejected_sources)),
                )
            diag.safe_delivery_ms = sanitization_ms
        return (projected if structured else public), diag

    @staticmethod
    def claim_limit(language):
        return ("ಕೆಲವು ವಿವರಣೆಗಳನ್ನು ಉಲ್ಲೇಖಿತ ಪಠ್ಯದಿಂದ ದೃಢಪಡಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಲಭ್ಯವಿದ್ದಲ್ಲಿ ಅಧಿಕೃತ ಪಠ್ಯವನ್ನು ಕೆಳಗೆ ನೋಡಿ."
                if language == "kn" else
                "Some explanations could not be verified from the cited text. See the official wording where available.")

    @staticmethod
    def citation_fallback(language, text, started, structured, *, notice=None):
        status = "insufficient_verified_evidence"
        message = notice or ("ಈ ಉತ್ತರಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಮೂಲ ಉಲ್ಲೇಖಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ." if language == "kn" else
                   "I couldn't verify the sources needed to answer this question.")
        public = AwarenessResponse(
            status=status, language=language, answer_text=message, legal_domains=[],
            evidence_ids=[], evidence=[], constitutional_articles=[], amendment_references=[],
            coverage_limitations=[], clarification_question=None, disclaimer=COPY[language]["disclaimer"],
            processing_ms=round((perf_counter() - started) * 1000, 2),
        )
        projected = None
        if structured:
            projected = StructuredAwarenessResponse(
                status=status, language=language, question_intent="legal_scenario", summary_claim_id="c1",
                sections=[ResponseSection(kind="answer", title=TITLES["answer"][language == "kn"], claim_ids=["c1"]),
                          ResponseSection(kind="disclaimer", title=TITLES["disclaimer"][language == "kn"])],
                claims=[ResponseClaim(id="c1", kind="unavailable", text=message)],
                evidence=[], official_references=[], constitutional_articles=[], constitutional_amendments=[],
                statutory_provisions=[], coverage_limitations=[], disclaimer=public.disclaimer,
                processing=Processing(elapsed_ms=public.processing_ms, method="unavailable"),
            )
        return public, projected

    async def _call_provider(self, packet, schema, max_output, inbound, diag):
        settings = self.settings
        if inbound > settings.max_input:
            diag.reason = "input_budget_exceeded"
            return None
        provider = self.provider or HTTPProvider(settings)
        diag.provider, diag.model = provider.name, provider.model
        reservation = inbound + max_output
        rate_in = settings.input_price or Decimal(0)
        rate_out = settings.output_price or Decimal(0)
        max_cost = (settings.max_input * rate_in + max_output * rate_out) / 1_000_000
        try:
            async with asyncio.timeout(settings.timeout):
                for attempt in range(settings.attempts):
                    day, reason = self.budget.reserve(reservation, max_cost)
                    if day is None:
                        diag.reason = reason
                        return None
                    diag.attempts += 1
                    try:
                        completion = await provider.complete(packet, schema, max_output)
                    except ProviderError as error:
                        diag.reason = error.reason
                        if (error.reason == "rate_limited" and error.retry_after is not None
                                and attempt + 1 < settings.attempts):
                            await asyncio.sleep(error.retry_after)
                            continue
                        return None
                    diag.input_tokens, diag.output_tokens = completion.input_tokens, completion.output_tokens
                    if diag.input_tokens is not None and diag.output_tokens is not None:
                        actual_cost = (rate_in * diag.input_tokens + rate_out * diag.output_tokens) / 1_000_000
                        self.budget.settle(day, reservation, diag.input_tokens + diag.output_tokens, max_cost, actual_cost)
                        if settings.input_price is not None:
                            diag.estimated_usd = actual_cost
                    if ((diag.output_tokens or 0) > max_output
                            or (diag.input_tokens or 0) > settings.max_input):
                        diag.reason = "provider_budget_exceeded"
                        return None
                    return completion
        except TimeoutError:
            diag.reason = "provider_timeout"
        return None

    async def normalize_query_with_groq(self, text, language, history, token):
        if not self.is_conversational() or self.availability(token) is not None:
            return None, ""
        packet = {"language": language, "question": redact_pii(text), "query_normalization": True}
        if history:
            packet["context"] = list(history)
        diag = Diagnostics()
        provider_name = self.provider.name if self.provider else self.settings.provider
        inbound = input_estimate(provider_name, packet, NORMALIZATION_SCHEMA)
        completion = await self._call_provider(packet, NORMALIZATION_SCHEMA, 120, inbound, diag)
        if completion is None:
            return None, ""
        try:
            parsed = QueryNormalization.model_validate(
                json.loads(completion.text, object_pairs_hook=strict_object), strict=True
            )
            return parsed.intent, " ".join(parsed.search_query.split())
        except (ValidationError, ValueError, TypeError):
            return None, ""

    async def generate_once(self, packet, allowed, diag):
        # Authorization has already been checked for this caller. Only a digest
        # of public evidence and the requested language keys an in-flight task.
        key = sha256(wire(packet).encode()).digest()
        if running := self.in_flight.get(key):
            pending, owner = running
            claims = await asyncio.shield(pending)
            diag.rejected_claims = owner.rejected_claims
            diag.reason = "duplicate_coalesced"
            return claims, diag
        if len(self.in_flight) >= 32:
            diag.reason = "provider_busy"
            return [], diag
        pending = asyncio.create_task(self.generate(packet, allowed, diag))
        self.in_flight[key] = pending, diag
        pending.add_done_callback(lambda _: self.in_flight.pop(key, None))
        return await asyncio.shield(pending), diag

    async def generate(self, packet, allowed, diag):
        completion = await self._call_provider(
            packet, DECLARED_SCHEMA, self.settings.max_output, diag.estimated_input_tokens, diag
        )
        if completion is None:
            return []
        validation_started = perf_counter()
        try:
            validated = parse_generation(completion.text, packet["language"])
            accepted = []
            for claim in validated.claims:
                try:
                    validate_generated_claim(claim, packet["language"], allowed)
                except ValueError:
                    diag.rejected_claims += 1
                else:
                    accepted.append(claim)
        except (ValidationError, ValueError, TypeError, RecursionError):
            diag.reason = "invalid_structured_output"
            return []
        finally:
            diag.validation_ms = (perf_counter() - validation_started) * 1000
        diag.reason = ("invalid_structured_output" if diag.rejected_claims else
                       "explained" if accepted else "provider_abstained")
        return accepted

    async def generate_conversational_once(self, packet, allowed, headings, diag):
        key = sha256(wire(packet).encode()).digest()
        if running := self.in_flight.get(key):
            pending, owner = running
            claims, summary, gap_note = await asyncio.shield(pending)
            diag.rejected_claims = owner.rejected_claims
            diag.reason = "duplicate_coalesced"
            return claims, summary, gap_note, diag
        if len(self.in_flight) >= 32:
            diag.reason = "provider_busy"
            return [], None, None, diag
        pending = asyncio.create_task(self.generate_conversational(packet, allowed, headings, diag))
        self.in_flight[key] = pending, diag
        pending.add_done_callback(lambda _: self.in_flight.pop(key, None))
        claims, summary, gap_note = await asyncio.shield(pending)
        return claims, summary, gap_note, diag

    async def generate_conversational(self, packet, allowed, headings, diag):
        completion = await self._call_provider(
            packet, CONVERSATIONAL_SCHEMA, self.settings.max_output, diag.estimated_input_tokens, diag
        )
        if completion is None:
            return [], None, None
        validation_started = perf_counter()
        try:
            validated = parse_conversational_generation(completion.text, packet["language"])
            accepted = []
            for claim in validated.claims:
                source = allowed.get(claim.source_id)
                if source is None or any(key in claim.text for key in allowed):
                    diag.rejected_claims += 1
                    continue
                if packet["language"] == "kn":
                    claim = claim.model_copy(update={"text": normalize_statute_names(claim.text)})
                try:
                    exact_excerpt = validate_conversational_claim(claim, source, packet["language"], headings)
                except ValueError:
                    diag.rejected_claims += 1
                else:
                    accepted.append(claim.model_copy(update={"excerpt": exact_excerpt}))
        except (ValidationError, ValueError, TypeError, RecursionError):
            diag.reason = "invalid_structured_output"
            return [], None, None
        finally:
            diag.validation_ms = (perf_counter() - validation_started) * 1000
        diag.reason = ("invalid_structured_output" if diag.rejected_claims else
                       "explained" if accepted else "provider_abstained")
        summary = validated.summary.strip() or None
        gap_note = validated.gap_note.strip() or None
        if packet["language"] == "kn":
            summary = normalize_statute_names(summary) if summary else None
            gap_note = normalize_statute_names(gap_note) if gap_note else None
        return accepted, summary, gap_note


def _apply_response_script(public, projected, response_script):
    if response_script != "kn-Latn":
        return public, projected
    updated_public = public.model_copy(update={
        "response_script": "kn-Latn",
        "answer_text": kannada_to_roman(public.answer_text),
        "coverage_limitations": [kannada_to_roman(item) for item in public.coverage_limitations],
        "clarification_question": (
            kannada_to_roman(public.clarification_question) if public.clarification_question else None
        ),
        "disclaimer": kannada_to_roman(public.disclaimer),
        "claims": [claim.model_copy(update={"text": kannada_to_roman(claim.text)}) for claim in public.claims],
    })
    if projected is None:
        return updated_public, None
    updated_projected = projected.model_copy(update={
        "response_script": "kn-Latn",
        "sections": [sec.model_copy(update={"title": kannada_to_roman(sec.title)}) for sec in projected.sections],
        "claims": [claim.model_copy(update={"text": kannada_to_roman(claim.text)}) for claim in projected.claims],
        "coverage_limitations": [kannada_to_roman(item) for item in projected.coverage_limitations],
        "clarification_question": (
            kannada_to_roman(projected.clarification_question) if projected.clarification_question else None
        ),
        "disclaimer": kannada_to_roman(projected.disclaimer),
    })
    return updated_public, updated_projected


def awareness_router():
    router = APIRouter(prefix="/api/awareness", tags=["Legal awareness"])

    async def respond(params, request, token, *, structured):
        start = perf_counter()
        original_text = params.text
        history = getattr(params, "history", ())
        pref_lang, explicit_script = language_preference(original_text)
        language = pref_lang or input_language(original_text, params.language)
        if notice := emergency_message(original_text, language):
            em_script = explicit_script or ("kn" if language == "kn" else "en")
            public, projected = Awareness.citation_fallback(language, "", start, structured, notice=notice)
            public, projected = _apply_response_script(public, projected, em_script)
            return projected if structured else public
        conv_state = analyze_conversation(original_text, params.language, history)
        text, language, response_script = conv_state.resolved_text, conv_state.language, conv_state.response_script
        user_only_history = user_turns(history)
        history_context = minimal_history_context(user_only_history) if conv_state.active_followup else []
        if conv_state.active_followup and conv_state.user_role != "complainant_or_first_party":
            history_context = [f"[Speaker role context: {conv_state.user_role}]", *history_context]
        params = ScenarioRequest(text=text, language=language)
        prepared = normalized_request(params)
        normalization_ms = (perf_counter() - start) * 1000
        runtime = request.app.state.retrieval
        service = runtime.service
        awareness_svc = request.app.state.awareness
        result = {"status": "retrieval_unavailable", "evidence": []}
        adversarial = bool(hostile(original_text) or ADVERSARIAL_BYPASS.search(normalize(original_text)))
        if service is not None:
            try:
                future = runtime.submit_awareness(prepared.text, prepared.language, request.app.state.domain_classifier)
                result = await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(future)), timeout=15)
            except (HTTPException, TimeoutError):
                pass
            cleaned_original = clean(original_text)
            if (result.get("status") in {"no_relevant_evidence", "clarification_required"}
                    and not result.get("evidence") and not result.get("coverage_limitations")
                    and not result.get("references") and not statutory_domains(cleaned_original)
                    and awareness_svc.is_conversational() and not adversarial
                    and not VAGUE.fullmatch(cleaned_original) and not UNRELATED.fullmatch(cleaned_original)
                    and not material_clarification(prepared.text, prepared.language)
                    and not EDUCATION_FEES.search(cleaned_original)
                    and len(cleaned_original) >= 6):
                intent_kind, normalized_query = await awareness_svc.normalize_query_with_groq(
                    original_text, language, tuple(history_context), token
                )
                if (intent_kind == "legal_query" and normalized_query
                        and normalized_query.casefold() != prepared.text.casefold()):
                    rescued_params = ScenarioRequest(text=normalized_query, language=language)
                    rescued_prepared = normalized_request(rescued_params)
                    try:
                        future = runtime.submit_awareness(
                            rescued_prepared.text, rescued_prepared.language, request.app.state.domain_classifier
                        )
                        rescued = await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(future)), timeout=15)
                        result = rescued
                        params = rescued_params
                        prepared = rescued_prepared
                    except (HTTPException, TimeoutError):
                        pass
                elif intent_kind == "clarification_needed":
                    result = {**result, "status": "clarification_required", "evidence": []}
        response, diagnostics = await awareness_svc.deliver(
            params, result, service.corpus if service else None, token, prepared=prepared, structured=structured,
            raw_question=original_text, history_context=tuple(history_context),
        )
        if response_script == "kn-Latn":
            if structured:
                _, response = _apply_response_script(
                    AwarenessResponse(
                        status=response.status, language=response.language, answer_text=response.claims[0].text,
                        legal_domains=[], evidence_ids=[], evidence=[], constitutional_articles=[],
                        amendment_references=[], coverage_limitations=response.coverage_limitations,
                        clarification_question=response.clarification_question,
                        disclaimer=response.disclaimer, processing_ms=response.processing.elapsed_ms,
                    ),
                    response, response_script,
                )
            else:
                response, _ = _apply_response_script(response, None, response_script)
        diagnostics.normalization_ms = normalization_ms
        request.state.awareness_diagnostics = diagnostics
        elapsed = round((perf_counter() - start) * 1000, 2)
        if structured:
            response.processing.elapsed_ms = elapsed
        else:
            response.processing_ms = elapsed
        return response

    @router.post("/explain", response_model=AwarenessResponse)
    async def explain(params: ScenarioRequest, request: Request,
                      x_amendlens_pilot: Annotated[str | None, Header(include_in_schema=False)] = None):
        return await respond(params, request, x_amendlens_pilot, structured=False)

    @router.post("/structured", response_model=StructuredAwarenessResponse, response_model_exclude_none=True)
    async def structured(params: AwarenessConversationRequest, request: Request,
                         x_amendlens_pilot: Annotated[str | None, Header(include_in_schema=False)] = None):
        try:
            return await respond(params, request, x_amendlens_pilot, structured=True)
        except HTTPException:
            raise
        except Exception as error:
            # An upstream proxy can also return 500. The stable code identifies this API.
            raise HTTPException(status_code=500, detail="awareness_processing_failed") from error

    return router
