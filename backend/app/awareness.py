"""Deterministic routing and structured contract for the separate awareness endpoint."""
import asyncio
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from secrets import compare_digest
from threading import Lock
from time import perf_counter
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from .contracts import Language, ScenarioRequest
from .awareness_context import answer_text, input_estimate, provider_context, verified_rows
from .awareness_routing import route
from .llm_providers import HTTPProvider, Provider, ProviderError, Settings, wire
from .retrieval_lexical import normalize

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
NUMBERS = re.compile(r"\d+[a-z]{0,3}(?:\([a-z0-9]+\))*", re.I)
LINK = re.compile(r"\b[a-z][a-z0-9+.-]{1,20}\s*://|\bmailto:|\bwww\.|\b[a-z0-9-]+\.[a-z]{2,63}\b", re.I)
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]
Status = Literal["verified_lookup", "verified_excerpt", "explained", "clarification_required",
                 "insufficient_verified_evidence", "partial_verified_evidence", "no_relevant_evidence",
                 "unsupported_legal_domain", "retrieval_unavailable", "provider_fallback"]
COPY = {
    "en": {
        "verified_lookup": "Here is the indexed official source.",
        "verified_excerpt": "Here are the verified sources available for this question.",
        "clarification_required": "More details are needed to find relevant evidence.",
        "insufficient_verified_evidence": "The verified corpus does not cover the requested issue.",
        "partial_verified_evidence": "The sources cover part of the question. Verified evidence is missing for the rest.",
        "no_relevant_evidence": "No relevant verified evidence was found.",
        "unsupported_legal_domain": "The current corpus has no verified statutory coverage for this legal domain.",
        "retrieval_unavailable": "Evidence retrieval is temporarily unavailable.",
        "provider_fallback": "An automated explanation is unavailable. The verified sources are shown below.",
        "disclaimer": "For legal awareness only. This is not legal advice.",
    },
    "kn": {
        "verified_lookup": "ಸೂಚಿಯಲ್ಲಿ ಲಭ್ಯವಿರುವ ಅಧಿಕೃತ ಮೂಲ ಇಲ್ಲಿದೆ.",
        "verified_excerpt": "ಈ ಪ್ರಶ್ನೆಗೆ ಲಭ್ಯವಿರುವ ಪರಿಶೀಲಿತ ಮೂಲಗಳು ಇಲ್ಲಿವೆ.",
        "clarification_required": "ಸಂಬಂಧಿತ ಸಾಕ್ಷ್ಯ ಹುಡುಕಲು ಇನ್ನಷ್ಟು ವಿವರ ಬೇಕು.",
        "insufficient_verified_evidence": "ಈ ವಿಷಯಕ್ಕೆ ಸಾಕಷ್ಟು ಪರಿಶೀಲಿತ ಕಾನೂನು ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "partial_verified_evidence": "ಮೂಲಗಳು ಪ್ರಶ್ನೆಯ ಒಂದು ಭಾಗವನ್ನು ಒಳಗೊಂಡಿವೆ. ಉಳಿದ ಭಾಗಕ್ಕೆ ಪರಿಶೀಲಿತ ಸಾಕ್ಷ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "no_relevant_evidence": "ಸಂಬಂಧಿತ ಪರಿಶೀಲಿತ ಸಾಕ್ಷ್ಯ ಸಿಗಲಿಲ್ಲ.",
        "unsupported_legal_domain": "ಈ ಕಾನೂನು ಕ್ಷೇತ್ರಕ್ಕೆ ಪರಿಶೀಲಿತ ಶಾಸನ ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ.",
        "retrieval_unavailable": "ಸಾಕ್ಷ್ಯ ಹುಡುಕಾಟ ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ.",
        "provider_fallback": "ಸ್ವಯಂಚಾಲಿತ ವಿವರಣೆ ಲಭ್ಯವಿಲ್ಲ. ಪರಿಶೀಲಿತ ಮೂಲಗಳನ್ನು ಕೆಳಗೆ ನೀಡಲಾಗಿದೆ.",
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


class EvidenceSource(BaseModel):
    id: str
    title: str
    document: str
    version: int
    provision: str
    kind: str
    excerpt: str
    language: Language
    verification: str
    url: str
    source_hash: str
    first_page: int
    last_page: int
    jurisdiction: str
    amendment: int | None = None


class TokenUsage(BaseModel):
    input_tokens: int | None
    output_tokens: int | None


class AwarenessResponse(BaseModel):
    status: Status
    language: Language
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
    official_references: list["OfficialReference"] = Field(default_factory=list)


class OfficialReference(BaseModel):
    title: str
    official_url: str
    status: Literal["reference_only"] = "reference_only"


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


class TokenBudget:
    """Per-worker UTC-day reservation. Unknown usage remains reserved."""

    def __init__(self, limit):
        self.limit = limit
        self.used: dict = {}
        self.lock = Lock()

    def reserve(self, amount):
        today = datetime.now(timezone.utc).date()
        with self.lock:
            if self.used.get(today, 0) + amount > self.limit:
                return None
            self.used = {today: self.used.get(today, 0) + amount}
            return today

    def settle(self, day, reservation, actual):
        with self.lock:
            if day in self.used:
                self.used[day] += actual - reservation


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def validate_generation(text, language, sources):
    result = Generated.model_validate(json.loads(text, object_pairs_hook=strict_object), strict=True)
    if result.language != language or (result.status == "explained") != bool(result.claims):
        raise ValueError("inconsistent generation")
    for claim in result.claims:
        source = sources.get(claim.source_id)
        if source is None or claim.excerpt not in source.excerpt:
            raise ValueError("unverified evidence reference")
        allowed = normalize(f"{source.provision} {source.amendment or ''} {source.excerpt}")
        if LINK.search(normalize(claim.text)) or not set(NUMBERS.findall(normalize(claim.text))) <= set(NUMBERS.findall(allowed)):
            raise ValueError("generated identifier outside source")
    return result


class Awareness:
    def __init__(self, settings: Settings, provider: Provider | None = None):
        self.settings = settings
        self.provider = provider
        self.budget = TokenBudget(settings.daily_tokens)
        self.in_flight = {}

    def availability(self, token):
        if self.provider is not None:
            return None
        settings = self.settings
        if settings.provider == "disabled":
            return "provider_disabled"
        if not settings.api_key:
            return "missing_credentials"
        if not settings.allow_billable:
            return "billable_usage_disabled"
        if not settings.pilot_token or not token or not compare_digest(
            token.encode(), settings.pilot_token.get_secret_value().encode()
        ):
            return "pilot_not_authorized"
        return None

    async def explain(self, request, result, corpus, token=None):
        started = perf_counter()
        result = {**result, "evidence": list(verified_rows(result["evidence"]))}
        state, rows, gaps, clarification = route(request, result, corpus)
        rows = list(verified_rows(rows))
        sources = [EvidenceSource.model_validate(item) for item in rows]
        diag = Diagnostics()
        claims = []
        if state == "explain":
            constitutional = [row for row in rows if row["document"] == "constitution-en"
                              and row["verification"] == "indexed_verified_edition"]
            context = provider_context(constitutional, corpus)
            # Only verified constitutional wording travels externally. The scenario never does.
            allowed = {key: EvidenceSource.model_validate(row) for key, row in context.items()}
            packet = {"language": request.language,
                      "evidence": [{key: getattr(source, key) for key in ("id", "excerpt", "language")}
                                   for source in allowed.values()]}
            provider_name = self.provider.name if self.provider else self.settings.provider
            diag.full_input_tokens = input_estimate(provider_name, {
                "language": request.language, "evidence": [
                    {key: row[key] for key in ("id", "excerpt", "language")} for row in constitutional
                ],
            }, DECLARED_SCHEMA)
            diag.estimated_input_tokens = input_estimate(provider_name, packet, DECLARED_SCHEMA)
            if not allowed or any("�" in source.excerpt for source in allowed.values()):
                diag.reason = "pilot_scope_unsupported"
            elif reason := self.availability(token):
                diag.reason = reason
            else:
                claims, diag = await self.generate_once(packet, allowed, diag)
            if claims:
                cited = {claim.source_id for claim in claims}
                returned = {source.id for source in sources}
                for source in allowed.values():
                    if source.id in cited - returned:
                        sources.append(source)
            state = "explained" if claims else "provider_fallback"
        articles = set()
        amendments = set()
        for source in sources:
            if source.document == "constitution-en" and re.fullmatch(r"\d+[A-Z]*(?:\([a-zA-Z0-9]+\))*", source.provision):
                articles.add(source.provision.split("(")[0])
            if source.amendment is not None:
                amendments.add(source.amendment)
        language = request.language
        public = AwarenessResponse(
            status=state, language=language,
            answer_text="\n".join(claim.text for claim in claims) if claims else
            answer_text(language, rows, state, COPY[language][state]),
            legal_domains=sorted({item["key"] for item in result.get("classifier_predictions", []) if item.get("key")}),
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
        )
        return public, diag

    async def generate_once(self, packet, allowed, diag):
        # Authorization has already been checked for this caller. Only a digest
        # of public evidence and the requested language keys an in-flight task.
        key = sha256(wire(packet).encode()).digest()
        if pending := self.in_flight.get(key):
            claims = await asyncio.shield(pending)
            diag.reason = "duplicate_coalesced"
            return claims, diag
        if len(self.in_flight) >= 32:
            diag.reason = "provider_busy"
            return [], diag
        pending = asyncio.create_task(self.generate(packet, allowed, diag))
        self.in_flight[key] = pending
        pending.add_done_callback(lambda _: self.in_flight.pop(key, None))
        return await asyncio.shield(pending), diag

    async def generate(self, packet, allowed, diag):
        settings = self.settings
        inbound = diag.estimated_input_tokens
        if inbound > settings.max_input:
            diag.reason = "input_budget_exceeded"
            return []
        provider = self.provider or HTTPProvider(settings)
        diag.provider, diag.model = provider.name, provider.model
        reservation = inbound + settings.max_output
        try:
            async with asyncio.timeout(settings.timeout):
                for attempt in range(settings.attempts):
                    day = self.budget.reserve(reservation)
                    if day is None:
                        diag.reason = "daily_budget_exhausted"
                        return []
                    diag.attempts += 1
                    try:
                        completion = await provider.complete(packet, DECLARED_SCHEMA, settings.max_output)
                    except ProviderError as error:
                        diag.reason = error.reason
                        if (error.reason == "rate_limited" and error.retry_after is not None
                                and attempt + 1 < settings.attempts):
                            await asyncio.sleep(error.retry_after)
                            continue
                        return []
                    diag.input_tokens, diag.output_tokens = completion.input_tokens, completion.output_tokens
                    if diag.input_tokens is not None and diag.output_tokens is not None:
                        self.budget.settle(day, reservation, diag.input_tokens + diag.output_tokens)
                        if settings.input_price is not None:
                            diag.estimated_usd = (settings.input_price * diag.input_tokens
                                                  + settings.output_price * diag.output_tokens) / 1_000_000
                    if ((diag.output_tokens or 0) > settings.max_output
                            or (diag.input_tokens or 0) > settings.max_input):
                        diag.reason = "provider_budget_exceeded"
                        return []
                    try:
                        validated = validate_generation(completion.text, packet["language"], allowed)
                    except (ValidationError, ValueError, TypeError, RecursionError):
                        diag.reason = "invalid_structured_output"
                        return []
                    diag.reason = "explained" if validated.claims else "provider_abstained"
                    return validated.claims
        except TimeoutError:
            diag.reason = "provider_timeout"
        return []


def awareness_router():
    router = APIRouter(prefix="/api/awareness", tags=["Legal awareness"])

    @router.post("/explain", response_model=AwarenessResponse)
    async def explain(params: ScenarioRequest, request: Request,
                      x_amendlens_pilot: Annotated[str | None, Header(include_in_schema=False)] = None):
        start = perf_counter()
        runtime = request.app.state.retrieval
        service = runtime.service
        result = {"status": "retrieval_unavailable", "evidence": []}
        if service is not None:
            def search():
                return service.search(params.text, params.language, 5, request.app.state.domain_classifier,
                                      mode="hybrid_guided")
            try:
                result = await asyncio.wait_for(asyncio.wrap_future(runtime.submit(search)), timeout=15)
            except (HTTPException, TimeoutError):
                pass
        response, diagnostics = await request.app.state.awareness.explain(
            params, result, service.corpus.evidence if service else (), x_amendlens_pilot
        )
        request.state.awareness_diagnostics = diagnostics
        response.processing_ms = round((perf_counter() - start) * 1000, 2)
        return response

    return router
