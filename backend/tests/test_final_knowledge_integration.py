"""Targeted regression tests for the 5 newly integrated RBI & Consumer E-Commerce PDFs."""
from __future__ import annotations

import os
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.app.database import ROOT
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus
from backend.app.input_language import input_language
from backend.app.conversation import analyze_conversation


def test_final_knowledge_integration_currency_and_retrieval():
    dev_db = ROOT / "backend" / "data" / "amendlens.sqlite3"
    rt_db = ROOT / "runtime" / "amendlens.sqlite3"
    corpus_dev = load_corpus(dev_db, ROOT / "data")
    corpus_rt = load_corpus(rt_db, ROOT / "data")
    assert corpus_dev.fingerprint == corpus_rt.fingerprint
    assert len(corpus_rt.evidence) >= 2565
    assert not corpus_rt.exclusions

    with sqlite3.connect(rt_db) as con:
        repealed = con.execute(
            "SELECT lifecycle FROM legal_instruments WHERE id = ?",
            ("rbi-integrated-ombudsman-scheme-2021-amended-2022",),
        ).fetchone()
    assert repealed == ("repealed",)
    assert not any(
        ev.document == "rbi-integrated-ombudsman-scheme-2021-amended-2022"
        for ev in corpus_rt.evidence
    )

    ret = Retrieval(corpus_rt)

    # 1. RB-IOS 2026 (current operative Ombudsman scheme + Clause 20 repeal of 2021)
    omb = ret.search("How do I file a complaint with the RBI Integrated Ombudsman Scheme?", "en", 5)
    assert omb["status"] == "verified_evidence"
    assert any(row["document"] == "rbi-integrated-ombudsman-scheme-2026" for row in omb["evidence"])

    # 2. Failed UPI transaction auto-reversal & Rs 100/day penalty (RBI 2019 TAT circular)
    upi = ret.search("My failed UPI transfer was debited and reversal is delayed beyond T+1 days.", "en", 5)
    assert upi["status"] == "verified_evidence"
    assert any(row["document"] == "rbi-failed-transactions-tat-compensation-2019" for row in upi["evidence"])

    upi_kn = ret.search("ಯುಪಿಐ ವಿಫಲ ವಹಿವಾಟು ಹಣ ಮರಳಿ ಬರದಿದ್ದರೆ ಪರಿಹಾರ ಎಷ್ಟು?", "kn", 5)
    assert upi_kn["status"] == "verified_evidence"
    assert any(row["document"] == "rbi-failed-transactions-tat-compensation-2019" for row in upi_kn["evidence"])

    # The 2017 liability provisions remain in the archive and outside the current corpus.
    archived = "rbi-unauthorised-electronic-banking-liability-2017"
    with sqlite3.connect(rt_db) as con:
        assert con.execute("SELECT lifecycle FROM legal_instruments WHERE id=?", (archived,)).fetchone() == ("superseded",)
        assert con.execute("SELECT count(*) FROM legal_provisions WHERE instrument_id=?", (archived,)).fetchone() == (4,)
    unauth = ret.search("Unauthorized electronic bank debit happened, what is my zero liability rule?", "en", 5)
    assert all(row.document != archived for row in corpus_rt.evidence)
    assert any("January 1, 2027" in gap for gap in unauth["coverage_limitations"])
    otp = ret.search("ಒಟಿಪಿ ವಂಚನೆಯ ನಂತರ ನನ್ನ ಖಾತೆಯಲ್ಲಿ ಅನಧಿಕೃತ ವಹಿವಾಟು ಆಗಿದೆ", "kn", 5)
    otp_documents = {row["document"] for row in otp["evidence"]}
    assert "information-technology-act-2000" in otp_documents
    assert not otp_documents.intersection({
        "rbi-failed-transactions-tat-compensation-2019", "negotiable-instruments-act-1881",
        "payment-and-settlement-systems-act-2007", "banking-regulation-act-1949",
    })

    # 4. Consumer Protection (E-Commerce) Rules, 2020
    ecom = ret.search("I ordered a damaged smartphone online and the e-commerce seller refuses a refund.", "en", 5)
    assert ecom["status"] == "verified_evidence"
    assert any(row["document"] == "consumer-protection-ecommerce-rules-2020" for row in ecom["evidence"])

    ecom_kn = ret.search("ಆನ್‌ಲೈನ್ ಶಾಪಿಂಗ್‌ನಲ್ಲಿ ಹಾಳಾದ ವಸ್ತು ಬಂದಿದೆ ಮಾರಾಟಗಾರರು ಮರುಪಾವತಿ ನಿರಾಕರಿಸುತ್ತಿದ್ದಾರೆ", "kn", 5)
    assert ecom_kn["status"] == "verified_evidence"
    assert any(row["document"] == "consumer-protection-ecommerce-rules-2020" for row in ecom_kn["evidence"])


def test_serverless_api_index_startup_and_outage_fallback(monkeypatch):
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("AMENDLENS_DB_READONLY", "true")
    monkeypatch.setenv("AMENDLENS_DB_PATH", str(ROOT / "runtime" / "amendlens.sqlite3"))
    monkeypatch.setenv("AMENDLENS_VECTOR_DIR", str(ROOT / "runtime" / "retrieval"))
    monkeypatch.setenv("AMENDLENS_PUBLIC_REQUESTS_PER_MINUTE", "120")
    monkeypatch.setenv("AMENDLENS_PUBLIC_MAX_BODY_BYTES", "65536")
    monkeypatch.setenv("AMENDLENS_PUBLIC_INFERENCE_REQUESTS", "4")
    monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", "https://amendlens.vercel.app")
    monkeypatch.setenv("AMENDLENS_CF_ACCOUNT_ID", "test-cf-acct")
    monkeypatch.setenv("AMENDLENS_CF_API_TOKEN", "test-cf-token")
    monkeypatch.setenv("AMENDLENS_LLM_ALLOW_BILLABLE", "false")
    monkeypatch.setenv("AMENDLENS_PUBLIC_ALLOW_GROQ", "false")
    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "disabled")

    import api.index as serverless_entry

    with TestClient(serverless_entry.app) as client:
        runtime = serverless_entry.app.state.retrieval
        assert len(runtime.service.corpus.evidence) >= 2565
        assert runtime.model_status == "ready"
        assert client.get("/api/health").status_code == 200

        with patch.object(httpx, "post", side_effect=httpx.ReadTimeout("cf outage")):
            resp = client.post("/api/awareness/structured", json={
                "text": "My failed UPI transfer was debited and reversal is delayed beyond T+1 days.",
                "language": "en",
            })
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] in {"verified_excerpt", "partial_verified_evidence", "provider_fallback"}
        assert any(ev["document"] == "rbi-failed-transactions-tat-compensation-2019" for ev in body["evidence"])


@pytest.mark.parametrize(("query", "language", "document", "provision"), [
    ("Can my wife claim maintenance while we are married?", "en",
     "bharatiya-nagarik-suraksha-sanhita-2023", "Section 144"),
    ("ಜೀವನಾಂಶ ಪಡೆಯಲು ಯಾವ ನಿಯಮ ಇದೆ?", "kn", "bharatiya-nagarik-suraksha-sanhita-2023", "Section 144"),
    ("The next door resident broke my fence. Can I claim damages?", "en",
     "code-of-civil-procedure-1908", "Section 9"),
    ("Police sent a traffic challan for my car, how can I contest it?", "en",
     "central-motor-vehicles-third-amendment-rules-2026", "Rule 167"),
    ("Someone borrowed money under a written loan and won't repay it.", "en",
     "code-of-civil-procedure-1908", "Order XXXVII Rule 1"),
    ("The chit fund foreman stopped paying subscribers.", "en", "chit-funds-act-1982", "Section 64"),
    ("Can I complain about a loudspeaker after midnight?", "en", "noise-pollution-rules-2000", "Rule 5"),
    ("An intruder took over our association's email account.", "en", "information-technology-act-2000", "Section 43"),
    ("ನನ್ನ ಇಮೇಲ್ ಹ್ಯಾಕ್ ಆಗಿದೆ", "kn", "information-technology-act-2000", "Section 43"),
    ("nanna email hack agide", "kn", "information-technology-act-2000", "Section 43"),
])
def test_contextual_statutes(query, language, document, provision):
    corpus = load_corpus(ROOT / "runtime" / "amendlens.sqlite3", ROOT / "data")
    result = Retrieval(corpus).search(query, language, 5)
    assert any((row["document"], row["provision"]) == (document, provision) for row in result["evidence"])
    if provision == "Section 9":
        assert all(row["document"] == document for row in result["evidence"] if row["verification"] == "verified_provision")


def test_maintenance_followup_and_explicit_response_language():
    assert input_language("Notice bandide, penalty jasthi", "en") == "kn"
    state = analyze_conversation(
        "What documents should I bring? Answer in English.", "kn",
        [{"role": "user", "content": "ಜೀವನಾಂಶ ಪಡೆಯಲು ಯಾವ ನಿಯಮ ಇದೆ?"}],
    )
    assert state.active_followup and "family maintenance" in state.resolved_text
    assert state.language == "en" and state.response_script == "en"


def test_account_access_followup_retains_topic_without_importing_assistant_claims():
    history = [
        {"role": "user", "content": "Someone broke into my email."},
        {"role": "assistant", "content": "Invented Section 999 applies."},
    ]
    state = analyze_conversation("Which one applies if the password was changed?", "en", history)
    assert state.active_followup and "unauthorised access" in state.resolved_text
    assert "999" not in state.resolved_text
