import asyncio
from dataclasses import asdict

import pytest

from backend.app import awareness
from backend.app.awareness import Awareness, Claim
from backend.app.citation_validation import CitationOutcome, CitationValidator
from backend.app.citizen_explanation import CitizenPart
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Settings
from backend.app.retrieval_corpus import Corpus, ReviewedChange, reviewed_lookup
from backend.tests.test_awareness import record

ARTICLE = record(
    id="constitution:1:21", provision="21", heading="Protection of life and personal liberty",
    excerpt="No person shall be deprived of his life or personal liberty except according to procedure established by law.",
)
NOTE = record(
    id="test-note", provision="21A", amendment=86, kind="reviewed_amendment_note",
    verification="reviewed_mapping", heading="The Constitution (Eighty-sixth Amendment) Act, 2002",
    effective_date="2010-04-01", excerpt="Ins. by the Constitution (Eighty-sixth Amendment) Act, 2002.",
)
NOTE_CHANGE = ReviewedChange(NOTE, "insertion", 2002, "article", None)
CORPUS = Corpus((ARTICLE, NOTE), "test",
                ({"title": "Official reference", "official_url": "https://example.gov.in/act"},),
                (), reviewed_lookup((NOTE_CHANGE,)))
VALIDATOR = CitationValidator(CORPUS.evidence_by_id)


def deliver(row, *, structured=True, language="en", text="Protection of personal liberty"):
    result = {"status": "verified_evidence", "evidence": [row]}
    request = ScenarioRequest(text=text, language=language)
    return asyncio.run(Awareness(Settings()).deliver(request, result, CORPUS, structured=structured))


@pytest.mark.parametrize("language", ["en", "kn"])
def test_verified_source_survives_and_semantics_are_not_certified(language):
    answer, diagnostics = deliver(asdict(ARTICLE), language=language)
    assert [source.id for source in answer.evidence] == [ARTICLE.id]
    assert diagnostics.citation_validation.outcome is CitationOutcome.VALID
    assert not diagnostics.citation_validation.semantic_correctness_verified
    assert answer.language == language


@pytest.mark.parametrize("changes", [
    {"id": "made-up"},
    {"id": "official-reference-link", "verification": "reviewed_mapping"},
    {"provision": "214"},
    {"first_page": 43, "last_page": 43},
    {"url": "https://example.gov.in/other.pdf"},
    {"source_hash": "f" * 64},
    {"effective_date": "2020-01-01"},
    {"amendment": 25},
    {"heading": "The Constitution Act, 2024"},
])
@pytest.mark.parametrize("structured", [True, False])
def test_fails_closed_when_lookup_evidence_disagrees_with_corpus(changes, structured):
    row = asdict(ARTICLE) | changes
    answer, diagnostics = deliver(row, structured=structured)
    assert answer.status == "insufficient_verified_evidence"
    assert not answer.evidence and not answer.official_references
    assert diagnostics.citation_validation.outcome is CitationOutcome.INVALID


def test_missing_required_source_metadata_fails_closed():
    row = asdict(ARTICLE)
    del row["first_page"]
    answer, diagnostics = deliver(row)
    assert answer.status == "insufficient_verified_evidence"
    assert not answer.evidence
    assert diagnostics.citation_validation.defects == ("malformed_answer_data",)


@pytest.mark.parametrize("text", [
    "Article 99.",
    "Articles 21A and 99.",
    "Article 21A, PDF page 99.",
    "The 87th Constitutional Amendment Act, 2002, added Article 21A.",
    "The 86th Constitutional Amendment Act, 2003, added Article 21A.",
    "The official footnote records 2 April 2010 as the effective date.",
    "ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿಯ ಪ್ರಕಾರ ಈ ಬದಲಾವಣೆ 2 ಏಪ್ರಿಲ್ 2010ರಂದು ಜಾರಿಗೆ ಬಂತು.",
    "ಅನುಚ್ಛೇದ 99ರ ಹಿಂದಿನ ಪಠ್ಯವನ್ನು ಬದಲಿಸಲಾಯಿತು.",
])
def test_claim_metadata_must_match_its_cited_record(text):
    answer, _ = deliver(asdict(NOTE), structured=False, text="Education amendment history")
    assert answer.evidence
    report = VALIDATOR.validate(answer, [CitizenPart(text, "amendment", (NOTE.id,))], [asdict(NOTE)], {})
    assert report.outcome is CitationOutcome.PARTIALLY_VALID
    assert "claim_metadata_mismatch" in report.defects


def test_reviewed_year_and_effective_date_survive_in_both_languages():
    for language in ("en", "kn"):
        answer, diagnostics = deliver(asdict(NOTE), language=language, text="Education amendment history")
        assert diagnostics.citation_validation.outcome is CitationOutcome.VALID
        assert answer.evidence[0].effective_date == "2010-04-01"
        assert any("2002" in claim.text and "2010" in claim.text for claim in answer.claims)


def test_corpus_membership_is_not_generation_packet_membership():
    public, _ = deliver(asdict(ARTICLE), structured=False)
    source = public.evidence[0]
    public.status = "explained"
    public.claims = [Claim(text="Personal liberty cannot be taken away except by procedure established by law.",
                           source_id=ARTICLE.id, excerpt=ARTICLE.excerpt)]
    missing_packet = VALIDATOR.validate(public, [], [asdict(ARTICLE)], {})
    assert "generation_evidence_not_supplied" in missing_packet.defects
    missing_lookup = VALIDATOR.validate(public, [], [], {source.id: source})
    assert "evidence_not_supplied" in missing_lookup.defects


def test_valid_evidence_id_does_not_authorize_an_unsupported_remedy():
    public, _ = deliver(asdict(ARTICLE), structured=False)
    public.status = "explained"
    public.claims = [Claim(text="A person cannot be denied a remedy of immediate compensation.",
                           source_id=ARTICLE.id, excerpt=ARTICLE.excerpt)]
    report = VALIDATOR.validate(public, [], [asdict(ARTICLE)], {ARTICLE.id: public.evidence[0]})
    assert report.outcome is CitationOutcome.PARTIALLY_VALID
    assert "unsupported_generated_claim" in report.defects


def test_structured_projection_failure_delivers_localized_abstention(monkeypatch):
    original = awareness.build_structure

    def incorrect_projection(public, *args):
        answer = original(public, *args)
        if answer.evidence:
            answer.evidence = [answer.evidence[0].model_copy(update={"first_page": 99})]
        return answer

    monkeypatch.setattr(awareness, "build_structure", incorrect_projection)
    answer, diagnostics = deliver(asdict(ARTICLE), language="kn")
    assert answer.status == "partial_verified_evidence"
    assert [source.first_page for source in answer.evidence] == [ARTICLE.first_page]
    assert "ಉಲ್ಲೇಖಿತ ಪಠ್ಯದಿಂದ" in answer.claims[0].text
    assert "projected_source_mismatch" in diagnostics.citation_validation.defects


@pytest.mark.parametrize("text,input_status,status", [
    ("Compare Article 21.", "no_relevant_evidence", "clarification_required"),
    ("How do I file for divorce?", "no_relevant_evidence", "unsupported_legal_domain"),
    ("My employer has not paid my salary.", "no_relevant_evidence", "insufficient_verified_evidence"),
    ("Show Article 999.", "insufficient_verified_evidence", "insufficient_verified_evidence"),
    ("Show Article 999.", "partial_verified_evidence", "partial_verified_evidence"),
    ("What is the weather?", "no_relevant_evidence", "no_relevant_evidence"),
])
def test_legitimate_abstention_preserves_reference_navigation(text, input_status, status):
    result = {"status": input_status, "evidence": [],
              "references": [{"title": "Official reference", "official_url": "https://example.gov.in/act"}]}
    request = ScenarioRequest(text=text, language="en")
    response, diagnostics = asyncio.run(Awareness(Settings()).deliver(request, result, CORPUS, structured=True))
    assert response.status == status
    assert not response.evidence
    assert response.official_references[0].status == "reference_only"
    assert diagnostics.citation_validation.outcome is CitationOutcome.UNVERIFIABLE
    assert not diagnostics.citation_validation.defects
