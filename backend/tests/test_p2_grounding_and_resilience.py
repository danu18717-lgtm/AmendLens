"""P2 regression tests for PII over-redaction, grounding calibration, and Groq resilience."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import json
from types import SimpleNamespace

import httpx
from pydantic import SecretStr
import pytest

from backend.app.awareness_grounding import (
    validate_conversational_claim,
    validate_conversational_summary,
)
from backend.app.llm_providers import HTTPProvider, ProviderError, Settings
from backend.app.pii_redaction import redact_pii


def test_pii_redaction_preserves_statutory_numbers_dates_and_money():
    legal_text = (
        "Under Section 420, Section 173(1), and Article 21A (86th Amendment), "
        "on 2025-11-21 or 12 December 2002, I paid Rs. 50,000, ₹5,00,000, and Rs. 9876543210."
    )
    cleaned = redact_pii(legal_text)
    assert "Section 420" in cleaned
    assert "Section 173(1)" in cleaned
    assert "Article 21A" in cleaned
    assert "86th Amendment" in cleaned
    assert "2025-11-21" in cleaned
    assert "12 December 2002" in cleaned
    assert "Rs. 50,000" in cleaned
    assert "₹5,00,000" in cleaned
    assert "Rs. 9876543210" in cleaned


def test_pii_redaction_masks_kannada_digits_upi_and_bank_accounts():
    sensitive = (
        "My phone is +91 ೯೮೭೬೫೪೩೨೧೦, UPI user@okhdfcbank or pay@ptyes, "
        "A/c No: 123456789, IFSC HDFC0001234, Aadhaar 1234 5678 9012."
    )
    cleaned = redact_pii(sensitive)
    assert "9876543210" not in cleaned
    assert "user@okhdfcbank" not in cleaned
    assert "pay@ptyes" not in cleaned
    assert "123456789" not in cleaned
    assert "HDFC0001234" not in cleaned
    assert "1234 5678 9012" not in cleaned
    assert "[PHONE]" in cleaned
    assert "[UPI_ID]" in cleaned
    assert "[BANK_ACCOUNT]" in cleaned
    assert "[IFSC]" in cleaned
    assert "[ID_NUMBER]" in cleaned


def test_grounding_calibration_subsection_abbrev_and_ungrounded_fir():
    bns_115 = SimpleNamespace(
        id="s115",
        document="bharatiya-nyaya-sanhita-2023",
        title="The Bharatiya Nyaya Sanhita, 2023",
        provision="Section 115",
        kind="section",
        excerpt=(
            "(2) Whoever, except in the case provided for by sub-section (1) of section 122, "
            "voluntarily causes hurt, shall be punished with imprisonment."
        ),
        amendment=None,
        verification="verified_provision",
        effective_date="2024-07-01",
    )
    claim_ok = SimpleNamespace(
        source_id="s115",
        excerpt="(2) Whoever, except in the case provided for by sub-section (1) of section 122, voluntarily causes hurt",
        text="Under Section 115(2), hurt (e.g. bodily pain) is punishable except under Section 122(1).",
    )
    assert validate_conversational_claim(claim_ok, bns_115, "en")

    bnss_174 = SimpleNamespace(
        id="s174",
        document="bharatiya-nagarik-suraksha-sanhita-2023",
        title="The Bharatiya Nagarik Suraksha Sanhita, 2023",
        provision="Section 174",
        kind="section",
        excerpt="174. Information as to non-cognizable cases and investigation of such cases.—No police officer shall investigate...",
        amendment=None,
        verification="verified_provision",
        effective_date="2024-07-01",
    )
    with pytest.raises(ValueError, match="ungrounded FIR"):
        validate_conversational_summary(
            "You should immediately file an FIR under Section 174.",
            [bnss_174],
            "en",
        )


def test_groq_http_provider_pooling_retries_and_error_modes():
    settings = Settings(
        provider="groq",
        model="openai/gpt-oss-120b",
        api_key=SecretStr("test-key"),
        timeout=5.0,
        attempts=2,
    )
    packet = {"language": "en", "evidence": [{"id": "s1", "excerpt": "Article 21A", "language": "en"}]}

    # 1. Connection pooling + 503 transient recovery
    calls = 0

    def handler_503_then_200(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, json={"error": "busy"})
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"status": "explained"})}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )

    async def run_pooled():
        provider = HTTPProvider(settings, transport=httpx.MockTransport(handler_503_then_200))
        first = await provider.complete(packet, {"type": "object"}, 100)
        client_id_1 = id(provider._client)
        second = await provider.complete(packet, {"type": "object"}, 100)
        client_id_2 = id(provider._client)
        await provider.aclose()
        return first, second, client_id_1, client_id_2

    first, second, cid1, cid2 = asyncio.run(run_pooled())
    assert first.text and second.text
    assert cid1 == cid2
    assert calls == 3

    # 2. HTTP 429 with HTTP-date Retry-After (> 1.5s fails fast cleanly)
    future_date = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=30))

    def handler_429(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": future_date})

    async def run_429():
        provider = HTTPProvider(settings, transport=httpx.MockTransport(handler_429))
        try:
            await provider.complete(packet, {"type": "object"}, 100)
        finally:
            await provider.aclose()

    with pytest.raises(ProviderError) as exc_429:
        asyncio.run(run_429())
    assert exc_429.value.reason == "rate_limited"
    assert exc_429.value.retry_after is not None and exc_429.value.retry_after > 10

    # 3. Malformed response -> provider_malformed
    def handler_malformed(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    async def run_malformed():
        provider = HTTPProvider(settings, transport=httpx.MockTransport(handler_malformed))
        try:
            await provider.complete(packet, {"type": "object"}, 100)
        finally:
            await provider.aclose()

    with pytest.raises(ProviderError) as exc_malformed:
        asyncio.run(run_malformed())
    assert exc_malformed.value.reason == "provider_malformed"

    # 4. Timeout -> provider_timeout
    def handler_timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async def run_timeout():
        provider = HTTPProvider(settings, transport=httpx.MockTransport(handler_timeout))
        try:
            await provider.complete(packet, {"type": "object"}, 100)
        finally:
            await provider.aclose()

    with pytest.raises(ProviderError) as exc_timeout:
        asyncio.run(run_timeout())
    assert exc_timeout.value.reason == "provider_timeout"
