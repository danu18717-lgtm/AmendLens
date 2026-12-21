import asyncio
import sqlite3
from pathlib import Path
from backend.app.amendment_agent import extract_amendment_number, lookup_amendment
from backend.app.awareness import Awareness
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Settings


def test_all_recorded_amendments_lookup():
    db = Path(__file__).resolve().parents[2] / "runtime" / "amendlens.sqlite3"
    con = sqlite3.connect(db)
    nums = [r[0] for r in con.execute("SELECT DISTINCT amendment_number FROM constitution_changes WHERE amendment_number IS NOT NULL ORDER BY 1").fetchall()]
    con.close()
    assert len(nums) >= 101
    for num in nums:
        info = lookup_amendment(num, db)
        assert info is not None
        assert info["amendment_number"] == num
        assert info["notes"]


def test_amendment_agent_query_patterns_and_guardrails():
    assert extract_amendment_number("Explain Amendment 62.") == 62
    assert extract_amendment_number("42nd Constitutional Amendment") == 42
    aw = Awareness(Settings())
    for q, exp_st in (
        ("Explain Amendment 1.", "verified_lookup"),
        ("What happened in Amendment 62?", "verified_lookup"),
        ("Explain the 42nd Constitutional Amendment.", "verified_lookup"),
        ("What did the 101st Amendment change?", "verified_lookup"),
        ("Explain Amendment 999.", "insufficient_verified_evidence"),
    ):
        res, _ = asyncio.run(aw.deliver(ScenarioRequest(text=q, language="en"), {"status": "no_relevant_evidence", "evidence": []}, None, structured=True))
        assert res.status == exp_st
    res_norm, _ = asyncio.run(aw.deliver(ScenarioRequest(text="Was the 42nd Amendment good or bad?", language="en"), {"status": "no_relevant_evidence", "evidence": []}, None, structured=True))
    assert "does not judge" in (res_norm.answer_text or "").lower()
