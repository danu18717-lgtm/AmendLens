import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import public_deployment
from backend.app.constitution_index import build_constitution_index
from backend.app.database import initialize
from backend.app.knowledge import seed_knowledge
from backend.app.legal_catalogue import seed_legal_catalogue
from backend.app.main import create_app

ORIGIN = "https://amendlens.onrender.com"
ENDPOINT = "/api/awareness/structured"


@pytest.fixture
def public_app(monkeypatch, tmp_path):
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", ORIGIN)
    db_path = tmp_path / "public.sqlite"
    initialize(db_path)
    seed_knowledge(db_path)
    build_constitution_index(db_path)
    seed_legal_catalogue(db_path)
    return create_app(db_path)


def test_opt_in_and_explicit_origins(monkeypatch, tmp_path):
    monkeypatch.delenv("AMENDLENS_PUBLIC_MODE", raising=False)
    legacy = create_app(tmp_path / "local.sqlite")
    assert legacy.docs_url == "/docs"
    with TestClient(legacy) as client:
        assert client.get("/review").status_code == 200
        assert client.get("/api/startup").status_code == 200
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    for origins in ("", "*", "https://*.onrender.com", f"{ORIGIN}/"):
        monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", origins)
        with pytest.raises(ValueError, match="origin|ORIGINS"):
            create_app(tmp_path / "unsafe.sqlite")


def test_public_routes_and_cors(public_app, monkeypatch):
    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "openai")
    with TestClient(public_app) as client:
        assert public_app.state.awareness.settings.provider == "disabled"
        for path in ("/review", "/review/", "/api/review/summary", "/api/review/notes/1/page.png",
                     "/api/startup", "/api/retrieval/status", "/api/ml/status",
                     "/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
            assert client.get(path).status_code == 404
        assert client.post("/api/review/notes/1/decision").status_code == 404
        for path in ("/api/health", "/api/knowledge", "/api/constitution/statistics",
                     "/api/legal/catalogue"):
            resp = client.get(path)
            assert resp.status_code == 200
            assert resp.headers.get("x-content-type-options") == "nosniff"
            assert resp.headers.get("cache-control") == "no-store"
        preflight = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
        allowed = client.options(ENDPOINT, headers={**preflight, "Origin": ORIGIN})
        assert allowed.status_code == 200 and allowed.headers["Access-Control-Allow-Origin"] == ORIGIN
        denied = client.options(ENDPOINT, headers={**preflight, "Origin": "https://unlisted.example"})
        assert denied.status_code == 400 and "Access-Control-Allow-Origin" not in denied.headers
        denied = client.post(ENDPOINT, headers={"Origin": "https://unlisted.example"}, json={})
        assert denied.status_code == 403 and "Access-Control-Allow-Origin" not in denied.headers


def test_rate_limit_and_recovery(monkeypatch, tmp_path):
    now = 100
    monkeypatch.setattr(public_deployment, "monotonic", lambda: now)
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", ORIGIN)
    monkeypatch.setenv("AMENDLENS_PUBLIC_REQUESTS_PER_MINUTE", "2")
    with TestClient(create_app(tmp_path / "rate.sqlite")) as client:
        for ip in ("192.0.2.1", "192.0.2.2"):
            assert client.get("/api/health", headers={"CF-Connecting-IP": ip}).status_code == 200
        blocked = client.get("/api/health", headers={"Origin": ORIGIN})
        assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "60"
        assert blocked.headers["Access-Control-Allow-Origin"] == ORIGIN
        now += 60
        assert client.get("/api/health").status_code == 200


def test_body_limits_with_length_and_chunks(monkeypatch, tmp_path):
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", ORIGIN)
    monkeypatch.setenv("AMENDLENS_PUBLIC_MAX_BODY_BYTES", "128")
    with TestClient(create_app(tmp_path / "body.sqlite")) as client:
        marker = b"SYNTHETIC-QUESTION".ljust(129, b"x")
        for content in (marker, iter([marker[:80], marker[80:]])):
            result = client.post(ENDPOINT, content=content, headers={"Origin": ORIGIN})
            assert result.status_code == 413 and result.json()["detail"] == "request_body_too_large"
            assert result.headers["Access-Control-Allow-Origin"] == ORIGIN
        valid = b'{"text":"What happened?","language":"en"}'.ljust(128)
        assert client.post(ENDPOINT, content=valid, headers={"Content-Type": "application/json"}).status_code == 200


def test_public_inference_admission_and_private_error(public_app, monkeypatch, caplog):
    async def exercise():
        entered, release = asyncio.Event(), asyncio.Event()
        async with public_app.router.lifespan_context(public_app):
            original = public_app.state.awareness.deliver

            async def hold(*args, **kwargs):
                entered.set()
                await release.wait()
                return await original(*args, **kwargs)

            monkeypatch.setattr(public_app.state.awareness, "deliver", hold)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=public_app), base_url="http://test") as client:
                payload = {"text": "synthetic-sensitive-question", "language": "en",
                           "history": ["synthetic-sensitive-history"]}
                first = asyncio.create_task(client.post(ENDPOINT, json=payload))
                try:
                    await asyncio.wait_for(entered.wait(), timeout=3)
                    rejected = await client.post(ENDPOINT, json=payload)
                    assert rejected.status_code == 503 and rejected.headers["Retry-After"] == "1"
                    assert (await client.get("/api/health")).status_code == 200
                finally:
                    release.set()
                    assert (await first).status_code == 200

                async def fail(*args, **kwargs):
                    raise RuntimeError("synthetic-sensitive-question synthetic-sensitive-history")

                monkeypatch.setattr(public_app.state.awareness, "deliver", fail)
                error = await client.post("/api/awareness/explain", json={"text": payload["text"], "language": "en"})
                assert error.status_code == 500 and error.json()["detail"] == "awareness_processing_failed"
                assert "synthetic-sensitive" not in error.text

    asyncio.run(exercise())
    assert "Public API request failed" in caplog.text
    assert "synthetic-sensitive" not in caplog.text


def test_public_mode_groq_opt_in_blocks_paid_providers(monkeypatch, tmp_path):
    monkeypatch.setenv("AMENDLENS_PUBLIC_MODE", "true")
    monkeypatch.setenv("AMENDLENS_CORS_ORIGINS", ORIGIN)
    monkeypatch.setenv("AMENDLENS_PUBLIC_ALLOW_GROQ", "true")
    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "openai")
    monkeypatch.setenv("AMENDLENS_LLM_MODEL", "gpt-fixture")
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    app_openai = create_app(tmp_path / "openai.sqlite")
    with TestClient(app_openai):
        assert app_openai.state.awareness.settings.provider == "disabled"

    monkeypatch.setenv("AMENDLENS_LLM_PROVIDER", "groq")
    monkeypatch.setenv("AMENDLENS_LLM_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_fixture")
    app_groq = create_app(tmp_path / "groq.sqlite")
    with TestClient(app_groq):
        assert app_groq.state.awareness.settings.provider == "groq"
