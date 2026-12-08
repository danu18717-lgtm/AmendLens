import asyncio
from dataclasses import asdict, replace

import pytest

from backend.app.awareness import Awareness
from backend.app.citizen_explanation import CitizenPart, OPERATIONS, plain_note
from backend.app.claim_verification import ClaimOutcome, ClaimVerifier
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Settings
from backend.app.retrieval_corpus import Corpus, ReviewedChange, inactive_units, reviewed_lookup
from backend.tests.test_awareness import record
from backend.tests.test_citation_validation import NOTE, NOTE_CHANGE
from backend.tests.test_claim_verification import EDUCATION


def change(key, target, amendment, operation, *, year=2002, kind="article", parent=None, historical=False):
    note = replace(NOTE, id=key, provision=target, amendment=amendment, heading=f"Verified Act, {year}",
                   excerpt="Reviewed footnote referring to the change.", effective_date=None)
    return ReviewedChange(note, operation, year, kind, parent, historical)


OMISSION = change("historic-property", "19(1)(f)", 44, "omission", year=1978, kind="subclause",
                  parent="19(1)", historical=True)
SIBLING = record(id="sibling", provision="19(1)(g)", kind="subclause", parent="19(1)")
PARENT = record(id="parent", provision="19(1)", kind="clause", parent="19")
SIBLING_CHANGE = change("parent-history", "19(1)", 12, "modification", kind="clause", parent="19")
ASSEMBLY = change("reservation-house", "330A", 106, "insertion", year=2023)
CONDITIONS = change("reservation-conditions", "334A", 106, "insertion", year=2023)
SCHEDULE = record(id="schedule", provision="FIRST SCHEDULE", kind="schedule", parent=None)
SCHEDULE_CHANGE = change("schedule-history", "FIRST SCHEDULE", 100, "modification", year=2015, kind="schedule")
OTHER = record(id="other", provision="20")
OTHER_CHANGE = change("other-history", "20", 42, "substitution")
CONTAINING = change("containing", "PART III", 86, "modification", kind="part", historical=True)
BASE = (NOTE_CHANGE, OMISSION, SIBLING_CHANGE, ASSEMBLY, CONDITIONS, SCHEDULE_CHANGE, OTHER_CHANGE, CONTAINING)


def corpus(changes=BASE):
    return Corpus((EDUCATION, SIBLING, PARENT, OTHER, SCHEDULE,
                   *(item.source for item in changes if not item.historical_only)), "fixture", (), (),
                  reviewed_lookup(changes))


def deliver(query, language="en", *, structured=True, snapshot=None, rows=(), references=()):
    request = ScenarioRequest(text=query, language=language)
    result = {"status": "verified_evidence", "evidence": list(map(asdict, rows)), "references": list(references)}
    response, diag = asyncio.run(Awareness(Settings()).deliver(
        request, result, snapshot or corpus(), structured=structured))
    assert not diag.citation_validation.defects
    return response


def prose(response):
    return response.answer_text if hasattr(response, "answer_text") else " ".join(c.text for c in response.claims)


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("language,correct,incorrect", [
    ("en", "Did the 86th Amendment introduce Article 21A?", "Did the 42nd Amendment introduce Article 21A?"),
    ("kn", "86ನೇ ತಿದ್ದುಪಡಿ ಅನುಚ್ಛೇದ 21A ಸೇರಿಸಿತೇ?", "42ನೇ ತಿದ್ದುಪಡಿ ಅನುಚ್ಛೇದ 21A ಸೇರಿಸಿತೇ?"),
])
def test_exact_amendment_pair_and_independent_provision(language, correct, incorrect, structured):
    good = deliver(correct, language, structured=structured)
    assert NOTE.id in {item.id for item in good.evidence}
    assert OPERATIONS["insertion"][language == "kn"] in prose(good)
    bad = deliver(incorrect, language, structured=structured, rows=(OTHER_CHANGE.source, CONTAINING.source))
    assert {item.id for item in bad.evidence} == {EDUCATION.id}
    assert bad.status == "partial_verified_evidence"
    assert "42" not in prose(bad)


@pytest.mark.parametrize("operation", ["insertion", "substitution", "modification", "omission", "repeal"])
@pytest.mark.parametrize("language", ["en", "kn"])
def test_reviewed_operation_controls_rendering(language, operation):
    selected = change("operation", "21A", 86, operation)
    snapshot = corpus((selected,))
    verifier = ClaimVerifier(snapshot.evidence_by_id, language, snapshot.relationships)
    expected = plain_note(asdict(selected.source), language, change=selected)
    assert OPERATIONS[operation][language == "kn"] in expected
    claims = CitizenPart(expected, "amendment", (selected.source.id,))
    assert verifier.check_part(claims, {selected.source.id})[0] is ClaimOutcome.SUPPORTED
    different = "repeal" if operation != "repeal" else "insertion"
    wrong = plain_note(asdict(selected.source), language, change=replace(selected, operation=different))
    assert verifier.check_part(replace(claims, text=wrong), {selected.source.id})[1] is None


@pytest.mark.parametrize("structured", [True, False])
def test_omission_is_citable_history_without_current_text(structured):
    historical = deliver("Did Amendment 44 omit Article 19(1)(f)?", structured=structured)
    assert "omitted Article 19(1)(f)" in prose(historical)
    assert [item.id for item in historical.evidence] == [OMISSION.source.id]
    assert not historical.constitutional_articles
    current = deliver("Show Article 19(1)(f).", structured=structured, rows=(OMISSION.source,))
    assert not current.evidence
    assert current.status == "insufficient_verified_evidence"


def test_reviewed_omission_suppresses_legacy_chunk_and_its_descendants():
    current = record(id="legacy", provision="19(1)(f)", parent="19(1)", kind="subclause")
    descendant = record(id="descendant", provision="19(1)(f)(i)", parent=current.provision, kind="subclause")
    snapshot = corpus()
    evidence = (*snapshot.evidence, current, descendant)
    inactive = inactive_units(evidence, snapshot.relationships, BASE)
    snapshot = replace(snapshot, evidence=evidence, inactive_constitution_units=inactive)
    assert {current.id, descendant.id}.isdisjoint(snapshot.evidence_by_id)
    assert OMISSION.source.id in snapshot.evidence_by_id
    answer = deliver("Show Article 19(1)(f)(i).", snapshot=snapshot, rows=(descendant,))
    assert not answer.evidence


@pytest.mark.parametrize("query", ["Did Amendment 44 change Article 19(1)(g)?",
                                   "Did Amendment 44 change Article 19(1)?",
                                   "Did Amendment 12 change Article 19(1)(g)?"])
def test_sibling_and_parent_are_not_promoted(query):
    answer = deliver(query, rows=(OMISSION.source, SIBLING_CHANGE.source))
    assert answer.status == "partial_verified_evidence"
    assert not answer.constitutional_amendments


@pytest.mark.parametrize("language,question", [("en", "Did Amendment 100 amend the First Schedule?"),
                                                ("kn", "100ನೇ ತಿದ್ದುಪಡಿ ಅನುಸೂಚಿ ೧ ಬದಲಾಯಿಸಿತೇ?")])
def test_schedule_exact_target(language, question):
    answer = deliver(question, language)
    assert {e.id for e in answer.evidence} == {SCHEDULE.id, SCHEDULE_CHANGE.source.id}


@pytest.mark.parametrize("language,query", [("en", "Did the 106th Amendment add Articles 330A and 334A?"),
                                            ("kn", "106ನೇ ತಿದ್ದುಪಡಿ ಅನುಚ್ಛೇದಗಳು 330A ಮತ್ತು 334A ಸೇರಿಸಿತೇ?")])
def test_distinct_106th_amendment_targets_remain_separate(language, query):
    answer = deliver(query, language)
    assert {e.id for e in answer.evidence} == {ASSEMBLY.source.id, CONDITIONS.source.id}
    assert "330A" in prose(answer) and "334A" in prose(answer)


def test_conflicting_and_unreviewed_mappings_are_not_selected():
    snapshot = corpus((NOTE_CHANGE, replace(NOTE_CHANGE, operation="repeal")))
    answer = deliver("Did Amendment 86 amend Article 21A?", snapshot=snapshot, rows=(NOTE,))
    assert {item.id for item in answer.evidence} == {EDUCATION.id}
    assert not snapshot.relationships


@pytest.mark.parametrize("language,text", [
    ("en", "The 86th Amendment was enacted on 1 April 2010."),
    ("en", "Article 21A was implemented on 1 April 2010."),
    ("kn", "ಅನುಚ್ಛೇದ 21A ಪ್ರಾಯೋಗಿಕವಾಗಿ 1 ಏಪ್ರಿಲ್ 2010ರಂದು ಜಾರಿಗೆ ಬಂತು."),
])
def test_recorded_effective_date_is_not_proof_of_another_event(language, text):
    snapshot = corpus()
    verifier = ClaimVerifier(snapshot.evidence_by_id, language, snapshot.relationships)
    assert verifier.check_part(CitizenPart(text, "amendment", (NOTE.id,)), {NOTE.id})[1] is None


@pytest.mark.parametrize("language,query", [
    ("en", "Does Section 4 of the Example Act implement Article 21A?"),
    ("kn", "ಉದಾಹರಣೆ ಕಾಯ್ದೆಯ ಕಲಂ 4 ಅನುಚ್ಛೇದ 21A ಅಡಿಯಲ್ಲಿ ಇದೆಯೇ?"),
])
def test_statutory_co_retrieval_and_reference_link_do_not_verify_a_relationship(language, query):
    statute = record(id="statute", document="statute-edition", provision="Section 4", verification="verified_provision")
    refs = ({"title": "Example Act", "official_url": "https://example.gov.in/act"},)
    snapshot = replace(corpus(), evidence=(*corpus().evidence, statute), references=refs)
    answer = deliver(query, language, snapshot=snapshot, rows=(statute,), references=refs)
    assert answer.status == "partial_verified_evidence"
    assert answer.evidence[0].id == EDUCATION.id
    assert answer.official_references[0].status == "reference_only"


@pytest.mark.parametrize("language,correct,wrong,ambiguous", [
    ("en", "Show Section 4 of the Example Act.", "Show Section 5 of the Example Act.", "Show Section 4."),
    ("kn", "Example Act ಕಲಂ ೪ ತೋರಿಸಿ.", "Example Act ಕಲಂ ೫ ತೋರಿಸಿ.", "ಕಲಂ ೪ ತೋರಿಸಿ."),
])
def test_explicit_statute_requires_exact_section_and_identifiable_edition(language, correct, wrong, ambiguous):
    act = record(id="act", title="Example Act", document="act", provision="Section 4",
                 verification="verified_provision", lifecycle="current")
    other = replace(act, id="other-act", title="Different Act", document="other-act")
    snapshot = replace(corpus(), evidence=(*corpus().evidence, act, other))
    assert [item.id for item in deliver(correct, language, snapshot=snapshot).evidence] == [act.id]
    assert not deliver(wrong, language, snapshot=snapshot, rows=(act,)).evidence
    assert deliver(ambiguous, language, snapshot=snapshot).status == "clarification_required"
