"""Targeted regression tests for the 5 newly integrated RBI & Consumer E-Commerce PDFs."""
from __future__ import annotations

import os
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx

from backend.app.database import ROOT
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus


def test_final_knowledge_integration_currency_and_retrieval():
    dev_db = ROOT / "backend" / "data" / "amendlens.sqlite3"
    rt_db = ROOT / "runtime" / "amendlens.sqlite3"
    corpus_dev = load_corpus(dev_db, ROOT / "data")
    corpus_rt = load_corpus(rt_db, ROOT / "data")
    assert corpus_dev.fingerprint == corpus_rt.fingerprint
    assert len(corpus_rt.evidence) == 2552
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

    # 3. Unauthorised electronic banking transaction (2017 Zero Liability <= 3 working days)
    unauth = ret.search("Unauthorized electronic bank debit happened, what is my zero liability rule?", "en", 5)
    assert unauth["status"] == "verified_evidence"
    assert any(row["document"] == "rbi-unauthorised-electronic-banking-liability-2017" for row in unauth["evidence"])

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
        assert len(runtime.service.corpus.evidence) == 2552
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
