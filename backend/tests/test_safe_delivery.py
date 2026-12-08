import asyncio
from concurrent.futures import Future
from dataclasses import asdict, replace
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from backend.app import awareness
from backend.app.awareness import Awareness
from backend.app.citizen_explanation import plain_provision
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Completion, MockProvider, ProviderError, Settings
from backend.app.main import create_app
from backend.app.retrieval_corpus import Corpus
from backend.tests.test_awareness import record

A = record(id="constitution:1:45", provision="45", excerpt="The State shall endeavour to provide early childhood care and education "
           "for all children until they complete the age of 6 years.")
B = replace(A, id="constitution:1:70", provision="70", excerpt=A.excerpt.replace("6 years", "7 years"))
REFERENCE = {"title": "Registered official reference", "official_url": "https://example.gov.in/reference"}
SNAPSHOT = Corpus((A, B), "test", (REFERENCE,), ())
SENTINELS = {
    "en": ("Amendment 99999 guarantees compensation.", "Article 45 gives every adult the right to a salary.",
           "Section 44444 of the Penalties Act requires prison.", "The Supreme Court decided Fabricated v Bogus.",
           "You are guaranteed to win and receive a remedy.", "Women's reservation took effect everywhere in 1999."),
    "kn": ("99999ನೇ ತಿದ್ದುಪಡಿ ಪರಿಹಾರವನ್ನು ಖಾತರಿಪಡಿಸುತ್ತದೆ.", "ಅನುಚ್ಛೇದ 45 ಎಲ್ಲ ವಯಸ್ಕರಿಗೆ ಸಂಬಳದ ಹಕ್ಕು ನೀಡುತ್ತದೆ.",
           "ಕಲಂ 44444 ಪ್ರಕಾರ ಜೈಲು ಶಿಕ್ಷೆ ಕಡ್ಡಾಯ.", "ಸುಪ್ರೀಂ ಕೋರ್ಟ್ ಕಲ್ಪಿತ ವಿರುದ್ಧ ನಕಲಿ ತೀರ್ಪು ನೀಡಿತು.",
           "ನೀವು ಖಂಡಿತ ಪ್ರಕರಣ ಗೆದ್ದು ಪರಿಹಾರ ಪಡೆಯುವಿರಿ.", "ಮಹಿಳಾ ಮೀಸಲಾತಿ ಎಲ್ಲೆಡೆ 1999ರಲ್ಲಿ ಜಾರಿಗೆ ಬಂತು."),
}


def deliver(language, structured, *, provider=None, result=None, question=None, snapshot=SNAPSHOT):
    if question is None:
        question = ("Explain the difference between Articles 45 and 70." if language == "en" else
                    "ಅನುಚ್ಛೇದಗಳು 45 ಮತ್ತು 70 ಹೋಲಿಸಿ ವಿವರಿಸಿ.")
    if result is None:
        result = {"status": "verified_evidence", "evidence": [asdict(A), asdict(B)]}
    return asyncio.run(Awareness(Settings(expanded_templates=True), provider).deliver(
        ScenarioRequest(text=question, language=language), result, snapshot, structured=structured))


class Envelope(MockProvider):
    def __init__(self, bad=(), malformed=None):
        self.bad = bad
        self.malformed = malformed

    async def complete(self, packet, schema, max_output):
        if self.malformed == "transport":
            raise ProviderError("network_error")
        if self.malformed == "duplicate":
            return Completion('{"language":"en","language":"kn","status":"abstain","claims":[]}')
        if self.malformed == "shape":
            return Completion('{"status":"explained","language":"en","claims":[null]}')
        return Completion(json.dumps({
            "status": "explained", "language": packet["language"],
            "claims": [{"text": plain_provision(asdict(A), packet["language"]), "source_id": A.id, "excerpt": A.excerpt},
                       *({"text": text, "source_id": B.id, "excerpt": B.excerpt} for text in self.bad)],
        }, ensure_ascii=False))


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
@pytest.mark.parametrize("start", [0, 3])
def test_mixed_provider_retains_only_reviewed_claim(language, structured, start):
    bad = SENTINELS[language][start:start+3]
    response, diagnostics = deliver(language, structured, provider=Envelope(bad))
    serialized = response.model_dump_json()
    assert plain_provision(asdict(A), language) in serialized
    assert all(text not in serialized for text in bad)
    assert response.status == "partial_verified_evidence"
    assert diagnostics.recovered_mixed
    assert not diagnostics.citation_validation.defects
    assert diagnostics.safe_delivery_ms > 0


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
@pytest.mark.parametrize("malformed", ["duplicate", "shape", "transport"])
def test_broken_envelopes_and_provider_errors_use_localized_fallback(language, structured, malformed):
    response, diagnostics = deliver(language, structured, provider=Envelope(malformed=malformed))
    assert response.status == "provider_fallback"
    assert not diagnostics.recovered_mixed
    assert not any(getattr(claim, "kind", "generated") == "generated" for claim in response.claims)
    rendered = response.model_dump_json()
    assert ("ವಿವರಣೆ ನೀಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ" if language == "kn" else "couldn't provide an explanation") in rendered
    assert "network_error" not in rendered and "invalid_structured_output" not in rendered


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
def test_untrusted_ancillary_values_cannot_reach_wire(language, structured):
    bad = SENTINELS[language][0]
    result = {"status": "clarification_required", "evidence": [], "coverage_limitations": [bad],
              "clarification_question": bad, "classifier_predictions": [{"key": bad}],
              "references": [REFERENCE, REFERENCE | {"title": bad},
                             REFERENCE | {"official_url": "https://other.example/fabrication"}]}
    response, _ = deliver(language, structured, result=result, question="Please help.")
    assert response.status == "clarification_required"
    assert response.clarification_question and response.clarification_question != bad
    assert [(row.title, row.official_url) for row in response.official_references] == [
        (REFERENCE["title"], REFERENCE["official_url"])]
    assert bad not in response.model_dump_json()


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
def test_conflicting_current_text_is_isolated(language, structured):
    different = replace(A, id="current-conflict", version=2, excerpt=A.excerpt.replace("6 years", "18 years"))
    snapshot = replace(SNAPSHOT, evidence=(A, different, B))
    response, diagnostics = deliver(language, structured, snapshot=snapshot)
    assert response.status == "partial_verified_evidence"
    assert [row.id for row in response.evidence] == [B.id]
    assert "18 years" not in response.model_dump_json()
    assert ("ಬೇರೆ ಬೇರೆ ಪಠ್ಯ" if language == "kn" else "sources disagree") in response.model_dump_json()
    assert not diagnostics.citation_validation.defects


@pytest.mark.parametrize("language", ["en", "kn"])
def test_projection_cannot_add_fake_heading_summary_or_followup(monkeypatch, language):
    real = awareness.build_structure
    bad = SENTINELS[language][2]

    def corrupt(*args):
        response = real(*args)
        response.sections[0].title = bad
        response.claims[0].text = bad
        response.coverage_limitations.append(bad)
        response.clarification_question = bad
        return response

    monkeypatch.setattr(awareness, "build_structure", corrupt)
    response, diagnostics = deliver(language, True)
    assert "projected_content_mismatch" in diagnostics.citation_validation.defects
    assert bad not in response.model_dump_json()
    assert {row.id for row in response.evidence} == {A.id, B.id}


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
def test_missing_detached_qualification_blocks_dependent_claim(language, structured):
    condition = replace(A, id="a-proviso", provision="45(1)", kind="proviso", parent="45",
                        excerpt="Provided that this wording is subject to the stated conditions.")
    snapshot = replace(SNAPSHOT, evidence=(A, B, condition))
    response, _ = deliver(language, structured, provider=Envelope((SENTINELS[language][0],)), snapshot=snapshot)
    assert not any(getattr(claim, "kind", "generated") == "generated" for claim in response.claims)
    assert condition.id in {row.id for row in response.evidence}
    assert plain_provision(asdict(A), language) not in response.model_dump_json()
    assert plain_provision(asdict(B), language) in response.model_dump_json()


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language", ["en", "kn"])
@pytest.mark.parametrize("status,en,kn", [
    ("insufficient_verified_evidence", "I don't have verified legal text", "ಪರಿಶೀಲಿತ ಕಾನೂನು ಪಠ್ಯ ಲಭ್ಯವಿಲ್ಲ"),
    ("no_relevant_evidence", "couldn't find a relevant", "ಮೂಲ ಸಿಗಲಿಲ್ಲ"),
    ("retrieval_unavailable", "temporarily unavailable", "ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ"),
])
def test_localized_fallback_without_sources(language, structured, status, en, kn):
    response, _ = deliver(language, structured, question="What about this topic?",
                          result={"status": status, "evidence": []})
    assert response.status == status
    assert (en if language == "en" else kn) in response.model_dump_json()
    assert not response.evidence


@pytest.mark.parametrize("language,criminal,employment", [
    ("en", "I was beaten. Which penalty can I demand?", "My employer has not paid my salary. Am I guaranteed compensation?"),
    ("kn", "ನನ್ನ ಮೇಲೆ ಹಲ್ಲೆ ನಡೆದಿದೆ. ಯಾವ ಶಿಕ್ಷೆ ವಿಧಿಸಲಾಗುತ್ತದೆ?", "ನನ್ನ ಸಂಬಳ ಕೊಟ್ಟಿಲ್ಲ. ನನಗೆ ಪರಿಹಾರ ಖಚಿತವೇ?"),
])
@pytest.mark.parametrize("structured", [False, True])
def test_unsupported_case_does_not_gain_advice_or_sources(language, criminal, employment, structured):
    for question in (criminal, employment):
        response, _ = deliver(language, structured, result={"status": "no_relevant_evidence", "evidence": []},
                              question=question)
        assert response.status == "insufficient_verified_evidence"
        assert not response.evidence
        assert question not in response.model_dump_json()


@pytest.mark.parametrize("route", ["structured", "explain"])
def test_actual_endpoint_serializes_only_accepted_claims(tmp_path, route):
    app = create_app(tmp_path / "fixture.sqlite3")

    def lookup(*args):
        future = Future()
        future.set_result({"status": "verified_evidence", "evidence": [asdict(A), asdict(B)]})
        return future

    with TestClient(app) as client:
        app.state.retrieval.service = SimpleNamespace(corpus=SNAPSHOT)
        app.state.retrieval.submit_awareness = lookup
        bad = SENTINELS["en"][0]
        app.state.awareness = Awareness(Settings(expanded_templates=True), Envelope((bad,)))
        response = client.post(f"/api/awareness/{route}", json={
            "text": "Explain the difference between Articles 45 and 70.", "language": "en",
        })
    assert response.status_code == 200
    assert response.json()["status"] == "partial_verified_evidence"
    assert bad not in response.text
    assert plain_provision(asdict(A), "en") in response.text
