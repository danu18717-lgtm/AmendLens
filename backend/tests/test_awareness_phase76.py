import asyncio
from dataclasses import replace

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.app.awareness import Awareness
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import MockProvider, Settings
from backend.app.main import create_app
from backend.app.structured_awareness import StructuredAwarenessResponse
from backend.tests.test_awareness import RESULT, SOURCE, record

PROPERTY = dict(SOURCE, id="fixture-property", provision="300A", heading="Protection of property",
                excerpt="300A. Protection of property.—No person shall be deprived of his property save by authority of law.")
EQUALITY = dict(SOURCE, id="fixture-equality", provision="14", heading="Equality before law",
                excerpt="14. Equality before law.—The State shall not deny to any person equality before the law or "
                        "the equal protection of the laws within the territory of India.")


def get_response(text, *, rows=(PROPERTY,), status="verified_evidence", language="en", provider=None, **result):
    params = ScenarioRequest(text=text, language=language)
    response, _ = asyncio.run(Awareness(Settings(), provider).explain(
        params, {"status": status, "evidence": list(rows), **result}, (), structured=True))
    return response


def test_structured_route_preserves_legacy_shape(tmp_path):
    with TestClient(create_app(tmp_path / "fixture.sqlite3")) as client:
        query = {"text": "Show Article 21A", "language": "en"}
        legacy = client.post("/api/awareness/explain", json=query)
        structured = client.post("/api/awareness/structured", json=query)
        assert legacy.status_code == structured.status_code == 200
        assert "answer_text" in legacy.json() and "sections" not in legacy.json()
        assert structured.json()["schema_version"] == "1.0"
        assert StructuredAwarenessResponse.model_validate(structured.json()).clarification_question is None
        assert structured.json()["status"] == legacy.json()["status"] == "retrieval_unavailable"
        assert [item["kind"] for item in structured.json()["sections"]] == ["answer", "disclaimer"]
        assert client.post("/api/scenarios", json=query).json()["status"] == "unavailable"


def test_simple_response_keeps_verbatim_quote_only_in_evidence():
    response = get_response("Show Article 300A")
    body = response.model_dump_json()
    assert response.question_intent == "lookup"
    assert [item.kind for item in response.sections] == ["answer", "official_quotations", "disclaimer"]
    assert response.claims[0].evidence_ids == [PROPERTY["id"]]
    assert response.evidence[0].excerpt == PROPERTY["excerpt"]
    assert body.count(PROPERTY["excerpt"]) == 1


def test_comparison_links_both_provisions_and_keeps_explanations_together():
    response = get_response("Compare Articles 14 and 300A.", rows=(PROPERTY, EQUALITY))
    ids = {PROPERTY["id"], EQUALITY["id"]}
    assert response.question_intent == "comparison"
    assert set(response.claims[0].evidence_ids) == ids
    comparison = next(section for section in response.sections if section.kind == "comparison")
    assert len(comparison.claim_ids) == 2 and set(comparison.evidence_ids) == ids
    assert "Equality before law" in response.claims[0].text and "Protection of property" in response.claims[0].text


def test_official_reference_can_never_fill_a_statutory_gap():
    response = get_response("My employer has not paid my salary.", rows=(), status="insufficient_verified_evidence",
                            references=[{"title": "Official fixture", "official_url": "https://example.gov.in/act"}])
    assert response.question_intent == "legal_scenario"
    assert not response.evidence and not response.statutory_provisions
    assert [section.kind for section in response.sections] == ["answer", "official_references", "coverage", "disclaimer"]
    assert response.official_references[0].status == "reference_only"
    assert all(not claim.evidence_ids for claim in response.claims)


def test_verified_statute_and_practical_next_step_have_distinct_provenance():
    statute = dict(SOURCE, id="fixture-statute", document="fixture-act", provision="Section 3",
                   verification="verified_provision", kind="legal_section", jurisdiction="India")
    located = get_response("Show Section 3.", rows=(statute,))
    assert located.statutory_provisions[0].evidence_ids == [statute["id"]]
    assert not located.constitutional_articles
    practical = get_response("What is the practical effect of Article 300A?")
    next_step = next(section for section in practical.sections if section.kind == "next_steps")
    assert next_step.evidence_ids == [PROPERTY["id"]]
    assert any(claim.kind == "navigation" for claim in practical.claims)


def test_reservation_labels_avoid_repeated_clause_number_and_preserve_wording():
    row = replace(record(), id="reservation-fixture", provision="334A(1)", heading="(1)", kind="clause",
                  excerpt="The fixture is deliberately incomplete.")
    params = ScenarioRequest(text="Show Article 334A(1)", language="en")
    result = {"status": "verified_evidence", "evidence": [{**PROPERTY, **row.__dict__}]}
    response, _ = asyncio.run(Awareness(Settings()).explain(params, result, (row,)))
    assert "334A(1) — (1)" not in response.answer_text
    assert response.evidence[0].excerpt == row.excerpt
    structured, _ = asyncio.run(Awareness(Settings()).explain(params, result, (row,), structured=True))
    assert structured.claims[0].kind == "unavailable"
    assert "insufficient" in structured.claims[0].text


def test_generated_explanation_uses_evidence_span_and_kannada_sections():
    response = get_response("ಅನುಚ್ಛೇದ 21A ವಿವರಿಸಿ", rows=(SOURCE,), provider=MockProvider(), language="kn")
    generated = response.claims[0]
    assert generated.kind == "generated" and generated.evidence_ids == [SOURCE["id"]]
    start, end = generated.support_span
    assert response.evidence[0].excerpt[start:end] == SOURCE["excerpt"]
    assert response.sections[0].title == "ಉತ್ತರ"


@pytest.mark.parametrize("mutation", ["empty", "missing", "wrong", "reference_only", "unknown", "bad_span"])
def test_invalid_structures_are_rejected(mutation):
    response = get_response("Show Article 300A").model_dump()
    if mutation == "empty":
        response["sections"].append({"kind": "clarification", "title": "More information"})
    elif mutation == "missing":
        response["claims"][0]["evidence_ids"] = []
    elif mutation == "wrong":
        response["claims"][0]["evidence_ids"] = ["unknown"]
    elif mutation == "reference_only":
        response["evidence"][0]["verification"] = "reference_only"
    elif mutation == "unknown":
        response["sections"][0]["claim_ids"] = ["unknown"]
    else:
        response["claims"][0].update(kind="generated", support_span=(200, 300))
    with pytest.raises(ValidationError):
        StructuredAwarenessResponse.model_validate(response)
