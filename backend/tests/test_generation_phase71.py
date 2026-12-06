import json

import pytest

from backend.generation_phase71 import endpoint, grade, packets, route


def test_retrieval_origin_blocks_remote_and_credentials():
    assert endpoint("http://127.0.0.1:8000/") == "http://127.0.0.1:8000"
    for origin in ("https://127.0.0.1:8000", "http://localhost:8000",
                   "http://127.0.0.1:8000/api", "http://x@127.0.0.1:8000",
                   "http://127.0.0.1:8000?x=1", "http://example.org:8000"):
        with pytest.raises(ValueError):
            endpoint(origin)


def test_no_model_for_lookup_or_missing_coverage():
    source = [{"id": "fixture", "excerpt": "Archived wording."}]
    assert route({"route": "lookup"}, {"status": "verified_evidence"}, source) == "deterministic_lookup"
    for status in ("clarification_required", "retrieval_unavailable", "no_relevant_evidence",
                   "partial_verified_evidence", "insufficient_verified_evidence"):
        assert route({"route": "explain"}, {"status": status}, source) == status


def test_export_and_grading_restrict_sources_and_keep_human_review_pending():
    case = {"id": "one", "language": "kn", "required_evidence_ids": ["gold"]}
    row = {"case": case, "action": "explanation_candidate", "packet": {"query": "fixture"},
           "evidence": [{"id": "source", "excerpt": "Archived wording."}]}
    snapshot = {"rows": [row, {"case": {"id": "two"}, "action": "deterministic_lookup"}]}
    exported = packets(snapshot)
    assert [item["case_id"] for item in exported["requests"]] == ["one"]
    assert "required_evidence_ids" not in json.dumps(exported)

    def assess(source_id, excerpt):
        data = {"language": "kn", "status": "explained",
                "claims": [{"text": "Fixture.", "source_id": source_id, "excerpt": excerpt}]}
        return grade(snapshot, [{"case_id": "one", "response_text": json.dumps(data)}])["results"][0]

    assert assess("source", "Archived wording.")["semantic_and_kannada_review"] == "pending"
    assert assess("other", "Archived wording.")["issues"] == ["unapproved_evidence_id"]
    assert assess("source", "Invented wording.")["issues"] == ["quote_not_in_source"]
