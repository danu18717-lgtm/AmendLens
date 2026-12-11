import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import numpy as np
import pytest

from backend.app.awareness_routing import overview_targets as _unused  # noqa: F401
from backend.app.conversation import resolve_question
from backend.app.database import ROOT, connect, is_readonly_database
from backend.app.emergency import emergency_message
from backend.app.input_language import input_language
from backend.app.main import create_app
from backend.app.pii_redaction import redact_pii
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus
from backend.app.retrieval_vectors import DIMENSION, NumpyDenseIndex, RemoteDenseEncoder
from backend.app.rights_overview import overview_targets


def test_numpy_dense_index_and_remote_encoder(monkeypatch, tmp_path):
    runtime_db = ROOT / "runtime" / "amendlens.sqlite3"
    runtime_vec = ROOT / "runtime" / "retrieval"
    corpus = load_corpus(runtime_db, ROOT / "data")
    manifest = json.loads((runtime_vec / "manifest.json").read_text(encoding="utf-8"))
    model_fp = manifest["descriptor"]["model"]

    # Pick exact vector 42 from vectors.f32 to guarantee cosine 1.0 match against item 42
    raw_matrix = np.frombuffer((runtime_vec / "vectors.f32").read_bytes(), dtype="<f4").reshape(len(corpus.evidence), DIMENSION)
    target_vec = (raw_matrix[42] * 3.0).tolist()

    class DummyResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"success": True, "result": {"data": [target_vec]}}

    def fake_post(url, headers=None, json=None, timeout=None):
        assert json["pooling"] == "cls"
        return DummyResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    encoder = RemoteDenseEncoder("acct-123", "tok-abc", model_fp)
    index = NumpyDenseIndex(corpus, encoder, runtime_vec)
    hits = index.rank("test query", 3)
    assert hits[0][0] == 42
    assert hits[0][1] == pytest.approx(1.0, abs=1e-4)

    # Graceful error mapping when remote endpoint fails
    def failing_post(url, headers=None, json=None, timeout=None):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "post", failing_post)
    with pytest.raises(RuntimeError, match="Remote dense encoding failed"):
        encoder.encode(["test"])


def test_readonly_runtime_database_and_vercel_cors(monkeypatch):
    runtime_db = ROOT / "runtime" / "amendlens.sqlite3"
    assert runtime_db.is_file()
    monkeypatch.setenv("AMENDLENS_DB_READONLY", "true")
    monkeypatch.setenv("AMENDLENS_DB_PATH", str(runtime_db))
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "amendlens-demo.vercel.app")
    monkeypatch.delenv("AMENDLENS_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("AMENDLENS_EMBEDDING_DIR", raising=False)
    monkeypatch.delenv("AMENDLENS_MODEL_DIR", raising=False)
    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "disabled")

    assert is_readonly_database(runtime_db) is True
    with connect(runtime_db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM constitution_units").fetchone()[0] == 2430

    with TestClient(create_app()) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["knowledge_status"] == "official_documents_available"
        assert client.get("/api/startup").status_code == 404
        assert client.get("/api/constitution/articles/21A").status_code == 200
        assert client.get("/api/legal/catalogue").status_code == 200

        # Same-origin POST via Vercel HTTPS production origin succeeds, unknown origin rejected
        ok = client.post(
            "/api/awareness/structured",
            headers={"Origin": "https://amendlens-demo.vercel.app"},
            json={"text": "Explain Article 21A", "language": "en"},
        )
        assert ok.status_code == 200
        assert "21A" in [a["provision"] for a in ok.json()["constitutional_articles"]]

        bad = client.post(
            "/api/awareness/structured",
            headers={"Origin": "https://evil.example.com"},
            json={"text": "Explain Article 21A", "language": "en"},
        )
        assert bad.status_code == 403


def test_phase10a_retrieval_safety_language_and_context():
    corpus = load_corpus(ROOT / "runtime" / "amendlens.sqlite3", ROOT / "data")
    retrieval = Retrieval(corpus)

    # Real-world consumer, OTP fraud, and FIR bribery phrasings now anchor cleanly without LLM rewrite
    res_consumer = retrieval.search(
        "I bought shoes from an online website, received wrong size, and the app is refusing a refund.", "en", 5
    )
    assert res_consumer["status"] == "verified_evidence"
    assert {"Section 35", "Section 39"} <= {e["provision"] for e in res_consumer["evidence"]}

    res_otp = retrieval.search(
        "Someone called pretending to be bank KYC and stole 25000 after I shared an OTP.", "en", 5
    )
    assert res_otp["status"] == "verified_evidence"
    assert {"Section 66D", "Section 318"} <= {e["provision"] for e in res_otp["evidence"]}

    res_bribe = retrieval.search("The local inspector asked me for 5000 cash to register my FIR.", "en", 5)
    assert res_bribe["status"] == "verified_evidence"
    assert {"Section 7", "Section 8"} <= {e["provision"] for e in res_bribe["evidence"]}

    res_duties = retrieval.search("What are my fundamental duties as an Indian citizen?", "en", 5)
    assert res_duties["status"] == "verified_evidence"
    assert any(e["provision"] == "51A" for e in res_duties["evidence"])

    res_women_res = retrieval.search("Which amendment introduced women's reservation in Parliament?", "en", 5)
    assert res_women_res["status"] == "verified_evidence"
    assert any(e["provision"] == "334A" for e in res_women_res["evidence"])

    # Verify vercel.json never strips data/raw PDFs required for cryptographic corpus verification
    vercel_cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    excl = vercel_cfg["functions"]["api/index.py"]["excludeFiles"]
    assert "data/raw" not in excl
    assert "runtime/" not in excl
    assert len(corpus.evidence) == 2400
    assert not corpus.exclusions

    # Specific arrest rights query must not be hijacked by generic rights overview
    assert overview_targets("what are my fundamental rights if police arrest me without warrant?") == set()

    # Emergency self-harm and mid-sentence harm detection
    sh = emergency_message("I want to kill myself right now", "en")
    assert sh is not None and "14416" in sh and "112" in sh
    assert emergency_message("Help please, I just stabbed someone", "en") is not None

    # Kanglish language preservation & Kannada digit PII redaction
    assert input_language("nanna sambala kottilla", "kn") == "kn"
    assert input_language("Explain Article 21", "kn") == "en"
    assert "[PHONE]" in redact_pii("ನನ್ನ ಫೋನ್ ನಂಬರ್ ೯೮೪೫೦೧೨೩೪೫")

    # Follow-up text preservation
    q, _ = resolve_question("How can I enforce this?", "en", ["Explain Article 21"])
    assert "article 21" in q.lower() and "enforce" in q.lower()
