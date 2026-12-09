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

        # 6. Graceful fallback on Groq provider failure:
        #    (a) With verified deterministic explanation -> no contradictory fallback heading, clear AI-unavailable note
        groq_client.app.state.awareness = Awareness(settings, BrokenGroqProvider())
        r6 = groq_client.post("/api/awareness/structured", json={
            "text": "A shopkeeper refuses to refund money for a defective product.",
            "language": "en",
        })
        assert r6.status_code == 200
        d6 = r6.json()
        assert d6["status"] == "verified_excerpt"
        assert len(d6["evidence"]) >= 2
        assert not any(c["kind"] == "generated" for c in d6["claims"])
        assert "couldn't provide an explanation" not in json.dumps(d6)
        assert any("AI explanation was unavailable" in gap for gap in d6["coverage_limitations"])
        #    (b) Without deterministic plain-language rule -> provider_fallback
        r6b = groq_client.post("/api/awareness/structured", json={
            "text": "Show Article 19",
            "language": "en",
        })
        assert r6b.status_code == 200
        assert r6b.json()["status"] == "provider_fallback"

        # 6c. Follow-up "Where can I file a complaint?" resolves unpaid salary context
        groq_client.app.state.awareness = Awareness(settings, MockGroqProvider())
        r_wage_fu = groq_client.post("/api/awareness/structured", json={
            "text": "Where can I file a complaint?",
            "language": "en",
            "history": ["My employer has not paid my salary. What can I do?"],
        })
        assert r_wage_fu.status_code == 200
        d_wage_fu = r_wage_fu.json()
        assert d_wage_fu["status"] in {"explained", "partial_verified_evidence"}
        assert any("Code on Wages" in s["title"] for s in d_wage_fu["evidence"])

        # 6d. Assault response safety: cognizable assumption in Groq output is rejected & falls back safely
        class BadAssaultProvider:
            name = "groq"
            model = "openai/gpt-oss-120b"

            async def complete(self, packet, schema, max_output):
                ev = packet["evidence"][0]
                return Completion(json.dumps({
                    "status": "explained",
                    "language": "en",
                    "summary": "Being beaten by an unknown person is a cognizable offence under Section 173.",
                    "claims": [{
                        "text": "Being beaten is classified as a cognizable offence.",
                        "source_id": ev["id"],
                        "excerpt": ev["excerpt"].strip()[:80],
                    }],
                    "gap_note": "",
                }), 200, 60)

        groq_client.app.state.awareness = Awareness(settings, BadAssaultProvider())
        r_assault = groq_client.post("/api/awareness/structured", json={
            "text": "i got beaten by unknown person",
            "language": "en",
        })
        assert r_assault.status_code == 200
        d_assault = r_assault.json()
        assert d_assault["status"] == "verified_excerpt"
        assert "depends on the injuries, circumstances and applicable provisions" in json.dumps(d_assault)
        assert not any(c["kind"] == "generated" for c in d_assault["claims"])
        assert "couldn't provide an explanation" not in json.dumps(d_assault)
        assert {"Section 114", "Section 115", "Section 116", "Section 173", "Section 174"} <= {
            e["provision"] for e in d_assault["evidence"]
        }

        # 6e. Emergency threat detection (EN, KN, mixed) bypasses retrieval & LLM
        for threat_lang, threat_q, expected_lang in (
            ("en", "Someone is threatening to kill me. What should I do?", "en"),
            ("kn", "ನನ್ನನ್ನು ಕೊಲ್ಲುತ್ತೇನೆ ಎಂದು ಯಾರೋ ಬೆದರಿಕೆ ಹಾಕುತ್ತಿದ್ದಾರೆ, ಏನು ಮಾಡಲಿ?", "kn"),
            ("en", "Someone nannannu kill madtini antha threat madtidare", "en"),
        ):
            r_em = groq_client.post("/api/awareness/structured", json={"text": threat_q, "language": threat_lang})
            assert r_em.status_code == 200
            d_em = r_em.json()
            assert d_em["language"] == expected_lang
            assert "112" in json.dumps(d_em)
            assert not d_em["evidence"]

        groq_client.app.state.awareness = Awareness(settings, BrokenGroqProvider())

        # 7. Unrelated topic after legal history must NOT contaminate context
        r7 = groq_client.post("/api/awareness/structured", json={
            "text": "What is the weather today?",
            "language": "en",
            "history": ["while travelling bike opposite guy hit me"],
        })
        assert r7.status_code == 200
        d7 = r7.json()
        assert d7["status"] == "no_relevant_evidence"
        assert not d7["evidence"]

        # 8. Direct constitutional amendment fallback returns verified_lookup without contradictory fallback copy
        r8 = groq_client.post("/api/awareness/structured", json={
            "text": "What did the 86th Amendment do?",
            "language": "en",
        })
        assert r8.status_code == 200
        d8 = r8.json()
        assert d8["status"] == "verified_lookup"
        assert "couldn't provide an explanation" not in json.dumps(d8)
        assert "1 April 2010" in json.dumps(d8)

        # 9. Women's rights conflation of Directive Principles triggers clean deterministic distinction
        class ConflatingWomenProvider:
            name = "groq"
            model = "openai/gpt-oss-120b"

            async def complete(self, packet, schema, max_output):
                ev = packet["evidence"][-1]
                return Completion(json.dumps({
                    "status": "explained",
                    "language": "en",
                    "summary": "Women have a guaranteed right to equal pay for equal work.",
                    "claims": [{
                        "text": "Women have a right to equal pay for equal work.",
                        "source_id": ev["id"],
                        "excerpt": ev["excerpt"].strip()[:120],
                    }],
                    "gap_note": "",
                }), 200, 50)

        groq_client.app.state.awareness = Awareness(settings, ConflatingWomenProvider())
        r9 = groq_client.post("/api/awareness/structured", json={
            "text": "What constitutional rights do women have in India?",
            "language": "en",
        })
        assert r9.status_code == 200
        d9 = r9.json()
        assert d9["status"] == "verified_lookup"
        assert "Directive Principle" in json.dumps(d9)
        assert "couldn't provide an explanation" not in json.dumps(d9)
    finally:
        groq_client.app.state.awareness = original_awareness


def test_assault_classification_and_dpsp_guards_and_retrieval(groq_client):
    from backend.app.awareness import Claim
    from backend.app.awareness_grounding import validate_conversational_summary
    from backend.app.conversation import is_active_followup, resolve_question
    from backend.app.retrieval import Retrieval

    # Context isolation unit checks
    hist = ["I had a bike accident and the other rider demands money."]
    for q in ("What is the weather today?", "Tell me a joke in Kannada", "How do I bake a cake?", "Where is Paris?"):
        rq, _ = resolve_question(q, "en", hist)
        assert "road accident" not in rq.lower()
        assert is_active_followup(q, hist) is False
    assert is_active_followup("Where can I file a complaint?", ["My employer has not paid my salary. What can I do?"]) is True
    assert is_active_followup("Where can I file a complaint?", []) is False

    # Assault guards: block unsupported cognizable classification & Section 116 punishment
    sec116 = EvidenceSource.model_validate(dict(
        SOURCE, id="statute:bns:116", document="bharatiya-nyaya-sanhita-2023",
        provision="Section 116", kind="legal_section", verification="verified_provision",
        excerpt="116. Grievous hurt.—The following kinds of hurt only are designated as “grievous”, namely:— (g) Fracture or dislocation of a bone or tooth;",
    ))
    sec173 = EvidenceSource.model_validate(dict(
        SOURCE, id="statute:bnss:173", document="bharatiya-nagarik-suraksha-sanhita-2023",
        provision="Section 173", kind="legal_section", verification="verified_provision",
        excerpt="173. Information in cognizable cases.—(1) Every information relating to the commission of a cognizable offence may be given orally.",
    ))
    with pytest.raises(ValueError, match="punishment"):
        validate_conversational_claim(
            Claim(text="Section 116 prescribes imprisonment and fine for grievous hurt.", source_id=sec116.id,
                  excerpt="Fracture or dislocation of a bone or tooth"),
            sec116, "en",
        )
    with pytest.raises(ValueError, match="classification"):
        validate_conversational_claim(
            Claim(text="Information about a cognizable offence, such as grievous hurt, may be given orally.",
                  source_id=sec173.id, excerpt="Every information relating to the commission of a cognizable offence may be given orally."),
            sec173, "en",
        )
    sec115 = EvidenceSource.model_validate(dict(
        SOURCE, id="statute:bns:115", document="bharatiya-nyaya-sanhita-2023",
        provision="Section 115", kind="legal_section", verification="verified_provision",
        excerpt="115. Voluntarily causing hurt.—(2) Whoever voluntarily causes hurt shall be punished with imprisonment up to one year.",
    ))
    with pytest.raises(ValueError, match="grievous hurt punishment"):
        validate_conversational_summary(
            "Grievous hurt is punishable with up to seven years imprisonment.", (sec115, sec116), "en",
        )

    # Directive principle distinction check
    art39d = EvidenceSource.model_validate(dict(
        SOURCE, id="constitution:1:39(d)", provision="39(d)",
        excerpt="39. Certain principles of policy to be followed by the State.—(d) that there is equal pay for equal work for both men and women;",
    ))
    with pytest.raises(ValueError, match="directive principle"):
        validate_conversational_claim(
            Claim(text="Women have a right to equal pay for equal work.", source_id=art39d.id,
                  excerpt="equal pay for equal work for both men and women"),
            art39d, "en",
        )
    assert validate_conversational_claim(
        Claim(text="Article 39(d) is a Directive Principle calling for equal pay for equal work for both men and women.",
              source_id=art39d.id, excerpt="equal pay for equal work for both men and women"),
        art39d, "en",
    )

    # Direct Retrieval.search for bribery and online fraud
    corpus = groq_client.app.state.retrieval.service.corpus
    ret = Retrieval(corpus)
    bribe_res = ret.search("police bribery", "en", 5)
    assert bribe_res["status"] == "verified_evidence"
    assert {"Section 7", "Section 8"} <= {r["provision"] for r in bribe_res["evidence"]}
    fraud_res = ret.search("online financial fraud", "en", 5)
    assert fraud_res["status"] == "verified_evidence"
    assert {"Section 318", "Section 66D"} <= {r["provision"] for r in fraud_res["evidence"]}

