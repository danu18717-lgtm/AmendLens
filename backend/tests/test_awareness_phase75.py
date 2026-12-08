import asyncio
from dataclasses import asdict

import pytest

from backend.app.awareness import Awareness
from backend.app.awareness_language import normalized_request
from backend.app.citizen_explanation import plain_provision
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Settings
from backend.app.retrieval_corpus import Corpus, ReviewedChange, reviewed_lookup
from backend.tests.test_awareness import SOURCE, record


def test_aliases_preserve_references_language_and_unrecognized_words():
    request = ScenarioRequest(text="anuchheda ೨೧ enu helutte? Keep-this-word", language="kn")
    normalized = normalized_request(request)
    assert normalized.language == "kn" and "ಅನುಚ್ಛೇದ 21 ಸರಳವಾಗಿ ವಿವರಿಸಿ" in normalized.text
    assert "keep-this-word" in normalized.text and "೨೧" in request.text
    assert normalized_request(ScenarioRequest(text="I met Heli", language="en")).text == "I met Heli"


@pytest.mark.parametrize("language,prompt,answer", [
    ("en", "Explain the significance of Amendment 91", "aged 7 to 12"),
    ("kn", "91ನೇ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿಯ ಮಹತ್ವ ವಿವರಿಸಿ", "7ರಿಂದ 12 ವರ್ಷದ"),
])
def test_significance_uses_live_values_from_the_linked_provision(language, prompt, answer):
    record_text = ("70. Example.—The State shall provide free and compulsory education to all children "
                   "of the age of seven to twelve years in such manner as the State may, by law, determine.")
    article = record(id="fixture-article", provision="70", excerpt=record_text)
    note = record(id="fixture-note", provision="70", kind="reviewed_amendment_note", verification="reviewed_mapping",
                  amendment=91, heading="Fixture Act, 2042", excerpt="Ins. by the Fixture Act.",
                  effective_date="2043-05-06")
    request = ScenarioRequest(text=prompt, language=language)
    corpus = Corpus((article, note), "fixture", (), (), reviewed_lookup(
        (ReviewedChange(note, "insertion", 2042, "article", None),)))
    response, diag = asyncio.run(Awareness(Settings()).deliver(
        request, {"status": "verified_evidence", "evidence": [asdict(note)]}, corpus))
    assert response.status == "verified_lookup" and diag.attempts == 0
    assert answer in response.answer_text
    assert "2042" in response.answer_text and "2043" in response.answer_text
    assert "fixture-note" not in response.answer_text and record_text not in response.answer_text
    assert {row.id: row.excerpt for row in response.evidence} == {note.id: note.excerpt, article.id: record_text}


def test_unknown_or_extended_legal_text_does_not_inherit_a_paraphrase():
    text = ("70. Example.—No person shall be deprived of his property save by authority of law. "
            "The protection excludes the fixture exception.")
    assert plain_provision(dict(SOURCE, excerpt=text), "en") is None


def test_significance_discloses_when_only_a_mapping_is_supported():
    note = record(id="fixture-note", kind="reviewed_amendment_note", verification="reviewed_mapping",
                  amendment=91, heading="Fixture Act, 2042", excerpt="Ins. by the Fixture Act.")
    request = ScenarioRequest(text="Explain the significance of Amendment 91", language="en")
    result = {"status": "verified_evidence", "evidence": [asdict(note)]}
    response, _ = asyncio.run(Awareness(Settings()).explain(request, result, (note,)))
    assert response.status == "verified_lookup"
    assert "insufficient to explain" in response.answer_text
