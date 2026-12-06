import asyncio
import json
from decimal import Decimal
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.awareness import Awareness
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Completion, HTTPProvider, MockProvider, ProviderError, Settings
from backend.app.main import create_app
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import Corpus

SOURCE = {
    "id": "constitution:1:21A", "title": "Constitution of India", "document": "constitution-en",
    "version": 1, "provision": "21A", "kind": "article", "excerpt": "Source excerpt about education.",
    "language": "en", "verification": "indexed_verified_edition", "url": "https://example.gov.in/pdf",
    "source_hash": "a" * 64, "first_page": 42, "last_page": 42, "jurisdiction": "India",
    "identifier_match": True,
}
RESULT = {"status": "verified_evidence", "evidence": [SOURCE]}


def run(service, text="Explain Article 21A", result=RESULT, language="en", token=None):
    return asyncio.run(service.explain(ScenarioRequest(text=text, language=language), result, (), token))


def test_configuration_masks_values_and_rejects_url_in_model(monkeypatch):
    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "openai")
    monkeypatch.setenv("AMENDLENS_LLM_MODEL", "gpt-fixture")
    monkeypatch.setenv("OPENAI_API_KEY", "unprinted-fixture-key")
    monkeypatch.setenv("AMENDLENS_LLM_PILOT_TOKEN", "unprinted-pilot")
    settings = Settings.from_env()
    assert settings.provider == "openai"
    assert "unprinted" not in str(settings) + repr(settings) + settings.model_dump_json()
    monkeypatch.setenv("AMENDLENS_LLM_MODEL", "https://other.example/model")
    with pytest.raises(ValidationError):
        Settings.from_env()


def test_lookup_clarification_and_unsupported_never_generate():
    service = Awareness(Settings(), MockProvider())
    assert run(service, "Show Article 21A")[0].status == "verified_lookup"
    amended = {"status": "verified_evidence", "evidence": [dict(SOURCE, amendment=106, identifier_match=False)]}
    assert run(service, "Which constitutional amendment introduced this reservation?", amended)[0].status == "verified_lookup"
    assert run(service, "ಯಾವ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ?", amended, "kn")[0].status == "verified_lookup"
    for status in ("clarification_required", "insufficient_verified_evidence", "no_relevant_evidence",
                   "partial_verified_evidence", "retrieval_unavailable"):
        request = {"status": status, "evidence": [], "clarification_question": "Need details"}
        public, diag = run(service, result=request)
        assert public.status == status
        assert diag.attempts == 0
    assert run(service, "Can you explain divorce?", {"status": "no_relevant_evidence", "evidence": []})[0].status == "unsupported_legal_domain"
    assert run(service, "Explain which remedy I should use under Article 21A")[0].status == "verified_lookup"


def test_live_provider_requires_key_opt_in_and_secret():
    config = {"provider": "openai", "model": "fixture"}
    assert run(Awareness(Settings(**config)))[1].reason == "missing_credentials"
    config["api_key"] = "fixture"
    assert run(Awareness(Settings(**config)))[1].reason == "billable_usage_disabled"
    config.update(allow_billable=True, pilot_token="secret")
    assert run(Awareness(Settings(**config)), token="wrong")[1].reason == "pilot_not_authorized"


def test_mock_payload_discards_scenario_and_keeps_source_metadata():
    class Inspect(MockProvider):
        async def complete(self, packet, schema, max_output):
            assert set(packet) == {"language", "evidence"}
            assert "Personal Identifier" not in json.dumps(packet)
            return await super().complete(packet, schema, max_output)

    settings = Settings(input_price=Decimal(".75"), output_price=Decimal("4.50"))
    text = "ಅನುಚ್ಛೇದ 21A ವಿವರಿಸಿ. Personal Identifier: redacted by omission"
    public, diag = run(Awareness(settings, Inspect()), text, language="kn")
    assert public.status == "explained"
    assert public.language == "kn" and public.evidence[0].language == "en"
    assert public.evidence_ids == [SOURCE["id"]]
    assert public.constitutional_articles == ["21A"]
    assert public.evidence[0].first_page == 42
    assert "provider" not in public.model_dump()
    assert public.token_usage.input_tokens == 100
    assert public.estimated_generation_cost_usd == Decimal("0.000255")
    assert diag.estimated_usd == Decimal("0.000255")
    assert diag.provider == "mock" and diag.input_tokens == 100


@pytest.mark.parametrize("payload", [
    "{",
    '{"status":"explained","language":"en","claims":[]}',
    '{"status":"explained","language":"en","claims":[{"text":"Fixture","source_id":"other","excerpt":"Source"}]}',
    '{"status":"explained","language":"en","claims":[{"text":"Read Article 999.","source_id":"constitution:1:21A","excerpt":"Source"}]}',
    '{"status":"explained","language":"en","claims":[{"text":"Go to https://evil.example","source_id":"constitution:1:21A","excerpt":"Source"}]}',
    '{"status":"explained","language":"en","claims":[{"text":"Fixture","source_id":"constitution:1:21A","excerpt":"Invented passage"}]}',
])
def test_invalid_generation_returns_only_verified_sources(payload):
    class Invalid(MockProvider):
        async def complete(self, packet, schema, max_output):
            return Completion(payload)
    response, diag = run(Awareness(Settings(), Invalid()))
    assert response.status == "provider_fallback"
    assert not response.claims
    assert response.evidence_ids == [SOURCE["id"]]
    assert diag.reason == "invalid_structured_output"


def test_timeout_rate_limit_and_budget():
    class Slow(MockProvider):
        async def complete(self, *args):
            await asyncio.sleep(.2)

    class Limited(MockProvider):
        async def complete(self, *args):
            raise ProviderError("rate_limited", 0)

    class OverOutput(MockProvider):
        async def complete(self, *args):
            return Completion("unused", 10, 600)

    assert run(Awareness(Settings(timeout=.03), Slow()))[1].reason == "provider_timeout"
    service = Awareness(Settings(attempts=2), Limited())
    assert run(service)[1].attempts == 2
    assert run(Awareness(Settings(max_input=256), MockProvider()))[1].reason == "input_budget_exceeded"
    assert run(Awareness(Settings(daily_tokens=64), MockProvider()))[1].reason == "daily_budget_exhausted"
    assert run(Awareness(Settings(), OverOutput()))[1].reason == "provider_budget_exceeded"


@pytest.mark.parametrize("name,host,header,response", [
    ("openai", "api.openai.com", "Authorization",
     {"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": "{}"}]}],
      "usage": {"input_tokens": 12, "output_tokens": 5}}),
    ("anthropic", "api.anthropic.com", "x-api-key",
     {"stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}],
      "usage": {"input_tokens": 12, "output_tokens": 5}}),
    ("gemini", "generativelanguage.googleapis.com", "x-goog-api-key",
     {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "{}"}]}}],
      "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 3, "thoughtsTokenCount": 2}}),
])
def test_http_adapter_contracts_without_network(name, host, header, response):
    async def transport(request):
        assert request.url.host == host and request.url.scheme == "https"
        assert "fixture-secret" in request.headers[header]
        assert "fixture-secret" not in str(request.url) and b"fixture-secret" not in request.content
        if name == "openai":
            assert json.loads(request.content)["store"] is False
        return httpx.Response(200, json=response)

    settings = Settings(provider=name, model="fixture", api_key="fixture-secret")
    provider = HTTPProvider(settings, httpx.MockTransport(transport))
    result = asyncio.run(provider.complete({"language": "en"}, {}, 500))
    assert result == Completion("{}", 12, 5)


def test_http_failure_bodies_cannot_leak_credentials():
    for status, reason in ((429, "rate_limited"), (503, "provider_unavailable"), (200, "provider_malformed")):
        async def transport(_):
            return httpx.Response(status, content=b"fixture-secret", headers={"Retry-After": "1"})
        settings = Settings(provider="openai", model="fixture", api_key="fixture-secret")
        provider = HTTPProvider(settings, httpx.MockTransport(transport))
        with pytest.raises(ProviderError, match=f"^{reason}$"):
            asyncio.run(provider.complete({}, {}, 500))


def test_bilingual_salary_regression():
    index = Retrieval(Corpus((SimpleNamespace(
        id="test", version=1, document="constitution-en", provision="21A", kind="article",
        title="Constitution", heading="Education", parent=None, excerpt="Education.",
        amendment=None, verification="indexed_verified_edition", lifecycle="indexed_edition",
        domain_ids=(0,),
    ),), "fixture", (), ()))
    for lang, text in (
        ("en", "My employer has not paid my salary for two months. Which section and deadline apply?"),
        ("kn", "ನನ್ನ ಸಂಬಳವನ್ನು ಇನ್ನೂ ಕೊಟ್ಟಿಲ್ಲ. ಯಾವ ಸೆಕ್ಷನ್ ಅನ್ವಯಿಸುತ್ತದೆ?"),
    ):
        result = index.search(text, lang, 5)
        assert result["status"] == "insufficient_verified_evidence"
        assert not result["evidence"]


def test_awareness_endpoint_does_not_replace_scenarios(tmp_path):
    with TestClient(create_app(tmp_path / "fixture.sqlite3")) as client:
        body = {"text": "Show Article 21A", "language": "en"}
        response = client.post("/api/awareness/explain", json=body)
        assert response.status_code == 200
        assert response.json()["status"] == "retrieval_unavailable"
        legacy = client.post("/api/scenarios", json=body)
        assert legacy.json() == {"status": "unavailable", "reason": "knowledge_not_configured",
                                 "language": "en", "evidence": []}
