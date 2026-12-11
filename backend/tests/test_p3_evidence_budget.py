"""P3 tests for clause-level evidence extraction and dynamic token budgeting."""
from __future__ import annotations

from backend.app.awareness_context import extract_clause_excerpt
from backend.app.llm_providers import DEFAULT_GROQ_MODEL, Settings


def test_extract_clause_excerpt_preserves_proviso_and_exceptions():
    long_statute = (
        "(1) Every landlord shall refund the security deposit upon termination of tenancy.\n"
        + ("(2) General administrative procedural details regarding routine ledger entries. " * 25)
        + "\nProvided that the landlord may deduct verified arrears of rent or damage charges.\n"
        + "Explanation.—Normal wear and tear shall not be treated as damage."
    )
    assert len(long_statute) > 1500
    budgeted = extract_clause_excerpt(long_statute, "landlord refund deposit", max_chars=700)
    assert len(budgeted) <= 700
    assert "(1) Every landlord shall refund the security deposit" in budgeted
    assert "Provided that the landlord may deduct verified arrears" in budgeted
    assert "Explanation.—Normal wear and tear" in budgeted


def test_default_groq_model_is_gpt_oss_20b(monkeypatch):
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "1")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.delenv("AMENDLENS_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("AMENDLENS_LLM_MODEL", raising=False)
    settings = Settings.from_env()
    assert DEFAULT_GROQ_MODEL == "openai/gpt-oss-20b"
    assert settings.model == "openai/gpt-oss-20b"
