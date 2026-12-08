import asyncio
from dataclasses import asdict

import pytest

from backend.app import awareness
from backend.app.awareness import Awareness
from backend.app.citizen_explanation import CitizenPart, plain_provision, reservation_summary
from backend.app.claim_verification import ClaimOutcome as Outcome, ClaimVerifier
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Settings
from backend.app.retrieval_corpus import Corpus, reviewed_lookup
from backend.tests.test_awareness import record
from backend.tests.test_citation_validation import NOTE, NOTE_CHANGE


EDUCATION = record(excerpt="The State shall provide free and compulsory education to all children of the age of six to "
                           "fourteen years in such manner as the State may, by law, determine.")
CONDITIONS = tuple(record(id=f"condition:{i}", provision=f"334A({i})", kind="clause", excerpt=text)
                   for i, text in enumerate((
    "Relevant figures from the first census taken after commencement have been published; "
    "reservation follows after an exercise of delimitation, and shall cease on expiration of a period of fifteen "
    "years from such commencement.",
    "Subject to the provisions of Articles 239AA, 330A and 332A, seats continue till such date as the Parliament may by law determine.",
    "Rotation of seats follows each subsequent exercise of delimitation as the Parliament may by law determine.",
    "Nothing in this article shall affect any representation until the dissolution.",
), 1))
CORPUS = Corpus((EDUCATION, NOTE, *CONDITIONS), "phase82-fixture", (), (), reviewed_lookup((NOTE_CHANGE,)))


@pytest.mark.parametrize("language,text,outcome", [
    ("en", "The State must provide free and compulsory education to all children aged 5 to 14.", Outcome.CONTRADICTED),
    ("kn", "೫ರಿಂದ ೧೪ ವರ್ಷದ ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬೇಕು.", Outcome.CONTRADICTED),
    ("en", "The State must not provide free and compulsory education to children.", Outcome.CONTRADICTED),
    ("kn", "ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬಾರದು.", Outcome.CONTRADICTED),
    ("en", "The State must provide free and compulsory education to all children aged 6 to 14.", Outcome.PARTIAL),
    ("kn", "6ರಿಂದ 14 ವರ್ಷದ ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬೇಕು.", Outcome.PARTIAL),
    ("en", "All children are entitled to free university education.", Outcome.UNVERIFIABLE),
    ("kn", "ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ ಉಚಿತ ವಿಶ್ವವಿದ್ಯಾಲಯ ಶಿಕ್ಷಣದ ಹಕ್ಕಿದೆ.", Outcome.UNVERIFIABLE),
])
def test_education_claims(language, text, outcome):
    verifier = ClaimVerifier(CORPUS.evidence_by_id, language)
    observed, replacement = verifier.check_part(CitizenPart(text, "explanation", (EDUCATION.id,)), {EDUCATION.id})
    assert observed is outcome
    if outcome is Outcome.PARTIAL:
        assert plain_provision(asdict(EDUCATION), language) in replacement.text
    else:
        assert replacement is None


@pytest.mark.parametrize("language,text", [
    ("en", "The official footnote records 2 April 2010 as the effective date of this change."),
    ("kn", "ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿಯ ಪ್ರಕಾರ ಈ ಬದಲಾವಣೆ 2 ಏಪ್ರಿಲ್ 2010ರಂದು ಜಾರಿಗೆ ಬಂತು."),
])
def test_wrong_date_with_real_citation(language, text):
    verifier = ClaimVerifier(CORPUS.evidence_by_id, language, CORPUS.relationships)
    assert verifier.check_part(CitizenPart(text, "amendment", (NOTE.id,)), {NOTE.id}) == (Outcome.CONTRADICTED, None)


@pytest.mark.parametrize("language,immediate,unsupported", [
    ("en", "Reservation takes effect immediately.", "Reservation was implemented nationwide in 2024."),
    ("kn", "ಮೀಸಲಾತಿ ತಕ್ಷಣ ಜಾರಿಗೆ ಬರುತ್ತದೆ.", "ಮೀಸಲಾತಿ ದೇಶದಾದ್ಯಂತ 2024ರಲ್ಲಿ ಜಾರಿಗೆ ಬಂತು."),
])
def test_reservation_distinguishes_conditions_from_implementation(language, immediate, unsupported):
    verifier = ClaimVerifier(CORPUS.evidence_by_id, language)
    expected = reservation_summary(list(map(asdict, CONDITIONS)), language)
    keys = set(expected.evidence_ids)
    assert len(keys) == 4
    assert verifier.check_part(expected, keys) == (Outcome.SUPPORTED, expected)
    for text, outcome in ((immediate, Outcome.CONTRADICTED), (unsupported, Outcome.UNVERIFIABLE)):
        assert verifier.check_part(CitizenPart(text, "qualification", expected.evidence_ids), keys) == (outcome, None)
    truncated = CitizenPart(expected.text, expected.kind, expected.evidence_ids[:-1])
    assert verifier.check_part(truncated, keys) == (Outcome.UNVERIFIABLE, None)


@pytest.mark.parametrize("language,question,bad", [
    ("en", "Does Article 21A guarantee free college for everyone?", "Everyone is entitled to free college."),
    ("kn", "ಅನುಚ್ಛೇದ 21A ಎಲ್ಲರಿಗೂ ಉಚಿತ ಕಾಲೇಜು ಶಿಕ್ಷಣ ನೀಡುತ್ತದೆಯೇ?", "ಎಲ್ಲರಿಗೂ ಉಚಿತ ಕಾಲೇಜು ಶಿಕ್ಷಣದ ಹಕ್ಕಿದೆ."),
])
@pytest.mark.parametrize("structured", [True, False])
def test_only_independently_supported_claims_reach_api(monkeypatch, language, question, bad, structured):
    original = awareness.citizen_parts

    def mixed(*args, **kwargs):
        return [*original(*args, **kwargs), CitizenPart(bad, "explanation", (EDUCATION.id,))]

    monkeypatch.setattr(awareness, "citizen_parts", mixed)
    result = {"status": "verified_evidence", "evidence": [asdict(EDUCATION)]}
    response, diagnostics = asyncio.run(Awareness(Settings()).deliver(
        ScenarioRequest(text=question, language=language), result, CORPUS, structured=structured))
    prose = " ".join(claim.text for claim in response.claims) if structured else response.answer_text
    assert bad not in prose
    assert plain_provision(asdict(EDUCATION), language) in prose
    assert response.evidence[0].id == EDUCATION.id
    assert response.coverage_limitations
    assert Outcome.UNVERIFIABLE.value in diagnostics.claim_outcomes
    assert not diagnostics.citation_validation.defects
