import asyncio
import json
from dataclasses import asdict

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.awareness import Awareness
from backend.app.awareness_grounding import resolve_verbatim_excerpt, validate_conversational_claim
from backend.app.awareness_models import EvidenceSource
from backend.app.contracts import ScenarioRequest
from backend.app.database import DATA, initialize
from backend.app.constitution_index import build_constitution_index
from backend.app.knowledge import seed_knowledge
from backend.app.legal_catalogue import seed_legal_catalogue
from backend.app.llm_providers import (
    DEFAULT_GROQ_MODEL,
    GROQ_CHAT_URL,
    Completion,
    HTTPProvider,
    ProviderError,
    Settings,
)
from backend.app.main import create_app
from backend.app.pii_redaction import minimal_history_context, redact_pii
from backend.app.statutory_seed import seed_reviewed_statutes
from backend.tests.test_awareness import SOURCE


def test_groq_env_configuration_and_model_validation(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_unprinted_secret_value")
    monkeypatch.delenv("AMENDLENS_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("AMENDLENS_LLM_MODEL", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    settings = Settings.from_env()
    assert settings.provider == "groq"
    assert settings.model == DEFAULT_GROQ_MODEL
    assert settings.max_input == 8000
    assert settings.max_output == 1800
    assert "gsk_unprinted_secret_value" not in str(settings) + repr(settings) + settings.model_dump_json()

    monkeypatch.setenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    assert Settings.from_env().model == "llama-3.3-70b-versatile"

    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "disabled")
    assert Settings.from_env().provider == "disabled"

    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "groq")
    monkeypatch.setenv("AMENDLENS_LLM_MODEL", "https://evil.example/model")
    with pytest.raises(ValidationError):
        Settings.from_env()


def test_groq_http_provider_contract_and_error_handling():
    captured = {}

    async def transport(request):
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content)
        assert "gsk_secret" not in str(request.url) and b"gsk_secret" not in request.content
        return httpx.Response(200, json={
            "choices": [{
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": json.dumps({
                    "status": "explained", "language": "en", "summary": "Summary",
                    "claims": [], "gap_note": "",
                })},
            }],
            "usage": {"prompt_tokens": 120, "completion_tokens": 35},
        })

    settings = Settings(provider="groq", model="openai/gpt-oss-120b", api_key="gsk_secret")
    provider = HTTPProvider(settings, httpx.MockTransport(transport))
    packet = {
        "language": "en",
        "question": "Explain Article 21A",
        "evidence": [{"id": SOURCE["id"], "excerpt": SOURCE["excerpt"], "language": "en"}],
    }
    completion = asyncio.run(provider.complete(packet, {"type": "object"}, 900))
    assert captured["url"] == GROQ_CHAT_URL
    assert captured["auth"] == "Bearer gsk_secret"
    assert captured["body"]["model"] == "openai/gpt-oss-120b"
    assert captured["body"]["reasoning_effort"] == "low"
    assert captured["body"]["response_format"]["type"] == "json_schema"
    assert completion.input_tokens == 120 and completion.output_tokens == 35

    llama = HTTPProvider(Settings(provider="groq", model="llama-3.3-70b-versatile", api_key="gsk_secret"))
    _, _, body = llama.request(packet, {"type": "object"}, 900)
    assert body["response_format"] == {"type": "json_object"}
    assert "reasoning_effort" not in body

    for status, reason in ((429, "rate_limited"), (401, "provider_unavailable"), (503, "provider_unavailable")):
        async def fail_transport(_):
            return httpx.Response(status, content=b"gsk_secret", headers={"Retry-After": "2"})

        err_provider = HTTPProvider(settings, httpx.MockTransport(fail_transport))
        with pytest.raises(ProviderError, match=f"^{reason}$"):
            asyncio.run(err_provider.complete(packet, {}, 500))


def test_pii_redaction_and_minimal_history():
    raw = (
        "My name is Ramesh Kumar, phone +91 98765 43210, email ramesh@example.com, "
        "UPI ramesh@okicici, Aadhaar 1234 5678 9012, PAN ABCDE1234F, "
        "bike KA 01 AB 1234, Flat #12, MG Road, PIN 560001. "
        "My employer has not paid my salary for 3 months."
    )
    redacted = redact_pii(raw)
    for sensitive in ("Ramesh Kumar", "98765", "ramesh@example.com", "ramesh@okicici",
                      "1234 5678 9012", "ABCDE1234F", "KA 01 AB 1234", "560001"):
        assert sensitive not in redacted
    assert "salary for 3 months" in redacted

    turns = minimal_history_context([
        "First turn ignored",
        "Second turn with phone 9876543210",
        "Third turn with email test@example.com",
    ])
    assert len(turns) == 2
    assert "9876543210" not in turns[0] and "test@example.com" not in turns[1]


def test_verbatim_excerpt_whitespace_resolution_and_conversational_validation():
    source = EvidenceSource.model_validate(dict(
        SOURCE,
        excerpt="21A. Right to education.—The State shall provide free and compulsory education to all children "
                "of the age of six to fourteen years in such manner as the State may, by law, determine.",
    ))
    resolved = resolve_verbatim_excerpt(
        "The State shall provide free and   compulsory education to all children of the age of six to fourteen years",
        source.excerpt,
    )
    assert resolved is not None and resolved in source.excerpt

    from backend.app.awareness import Claim

    valid = Claim(
        text="Article 21A requires the State to provide free and compulsory education for children aged six to fourteen, in the manner determined by law.",
        source_id=source.id,
        excerpt=resolved,
    )
    assert validate_conversational_claim(valid, source, "en") == resolved

    bad_ruling = Claim(
        text="The Supreme Court held that everyone gets free college under Article 21A.",
        source_id=source.id,
        excerpt=resolved,
    )
    with pytest.raises(ValueError, match="court ruling"):
        validate_conversational_claim(bad_ruling, source, "en")

    bad_section = Claim(
        text="Section 999 requires schools to refund fees under Article 21A.",
        source_id=source.id,
        excerpt=resolved,
    )
    with pytest.raises(ValueError, match="section identifier"):
        validate_conversational_claim(bad_section, source, "en")


@pytest.fixture(scope="module")
def groq_client(tmp_path_factory):
    database = tmp_path_factory.mktemp("groq") / "test.sqlite"
    initialize(database)
    seed_knowledge(database)
    build_constitution_index(database)
    seed_legal_catalogue(database)
    seed_reviewed_statutes(database, DATA)
    with TestClient(create_app(database)) as client:
        yield client


def test_groq_conversational_end_to_end_and_fallbacks(groq_client):
    packets = []

    class MockGroqProvider:
        name = "groq"
        model = "openai/gpt-oss-120b"

        async def complete(self, packet, schema, max_output):
            packets.append(packet)
            if packet.get("query_normalization"):
                return Completion(json.dumps({
                    "intent": "legal_query",
                    "search_query": "police demanding bribe",
                }), 40, 20)
            ev = packet["evidence"][0]
            lang = packet["language"]
            excerpt = ev["excerpt"].strip()[:120]
            if lang == "kn":
                return Completion(json.dumps({
                    "status": "explained",
                    "language": "kn",
                    "summary": "ಪರಿಶೀಲಿತ ಕಾನೂನು ಪಠ್ಯದ ಪ್ರಕಾರ ಸಂಬಂಧಿತ ನಿಯಮಗಳು ಕೆಳಗಿವೆ. ಷರತ್ತುಗಳು ಅನ್ವಯಿಸುತ್ತವೆ.",
                    "claims": [{
                        "text": "ಈ ಪ್ರಕರಣದಲ್ಲಿ ಅನ್ವಯವಾಗುವ ಕಾನೂನು ಷರತ್ತುಗಳು ಮತ್ತು ನಿಯಮಗಳನ್ನು ಪರಿಶೀಲಿತ ಮೂಲದಲ್ಲಿ ನೀಡಲಾಗಿದೆ.",
                        "source_id": ev["id"],
                        "excerpt": excerpt,
                    }],
                    "gap_note": "",
                }, ensure_ascii=False), 250, 80)
            return Completion(json.dumps({
                "status": "explained",
                "language": "en",
                "summary": "Under the cited verified provision, specific conditions and procedures apply to this dispute.",
                "claims": [{
                    "text": "The cited provision sets out the rule and conditions that apply, subject to the facts of the matter.",
                    "source_id": ev["id"],
                    "excerpt": excerpt,
                }],
                "gap_note": "These verified excerpts do not decide disputed facts in an individual case.",
            }), 260, 85)

    class BrokenGroqProvider:
        name = "groq"
        model = "openai/gpt-oss-120b"

        async def complete(self, packet, schema, max_output):
            raise ProviderError("provider_timeout")

    settings = Settings(provider="groq", model="openai/gpt-oss-120b", api_key="gsk_test", max_input=8000, max_output=1000)
    original_awareness = groq_client.app.state.awareness
    groq_client.app.state.awareness = Awareness(settings, MockGroqProvider())
    try:
        # 1. Informal/misspelled unpaid salary with PII redacted before Groq sees it
        r1 = groq_client.post("/api/awareness/structured", json={
            "text": "my boss didnt pay salry for 3 mnths, call me at 9876543210",
            "language": "en",
        })
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["status"] in {"explained", "partial_verified_evidence"}
        assert any(c["kind"] == "generated" for c in d1["claims"])
        assert any("Code on Wages" in s["title"] for s in d1["evidence"])
        assert "9876543210" not in json.dumps(packets[-1])

        # 2. Query-normalization rescue for messy Kanglish query
        r2 = groq_client.post("/api/awareness/structured", json={
            "text": "macha station alli constable kelthidare heavy cash",
            "language": "en",
        })
        assert r2.status_code == 200
        d2 = r2.json()
        assert any("Corruption" in s["title"] for s in d2["evidence"])

        # 3. Kannada follow-up on women's constitutional rights
        r3 = groq_client.post("/api/awareness/structured", json={
            "text": "What constitutional rights do women have in India?",
            "language": "en",
        })
        assert r3.status_code == 200
        assert {"14", "15(1)", "15(3)", "16(2)", "39(d)", "42"} <= {s["provision"] for s in r3.json()["evidence"]}

        # 4. Emergency safety bypasses Groq completely
        before_count = len(packets)
        r4 = groq_client.post("/api/awareness/structured", json={
            "text": "I murdered a person just now",
            "language": "en",
        })
        assert r4.status_code == 200
        assert "112" in r4.json()["claims"][0]["text"]
        assert len(packets) == before_count

        # 5. Legacy /api/awareness/explain compatibility
        r5 = groq_client.post("/api/awareness/explain", json={
            "text": "ಶಿಕ್ಷಣದ ಹಕ್ಕು ಬಗ್ಗೆ ತಿಳಿಸಿ",
            "language": "kn",
        })
        assert r5.status_code == 200
        d5 = r5.json()
        assert d5["language"] == "kn" and d5["status"] in {"explained", "partial_verified_evidence"}
        assert "21A" in d5["constitutional_articles"]

        # 6. Graceful fallback on Groq provider failure
        groq_client.app.state.awareness = Awareness(settings, BrokenGroqProvider())
        r6 = groq_client.post("/api/awareness/structured", json={
            "text": "A shopkeeper refuses to refund money for a defective product.",
            "language": "en",
        })
        assert r6.status_code == 200
        d6 = r6.json()
        assert d6["status"] == "provider_fallback"
        assert len(d6["evidence"]) >= 2
        assert not any(c["kind"] == "generated" for c in d6["claims"])
    finally:
        groq_client.app.state.awareness = original_awareness

