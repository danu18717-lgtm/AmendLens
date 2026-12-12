"""Tests for Cloudflare encoder PII redaction and CitationValidator effective_date year parity."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import httpx

from backend.app.citation_validation import CitationValidator
from backend.app.retrieval_vectors import DIMENSION, RemoteDenseEncoder


def test_remote_dense_encoder_redacts_pii_before_outbound_post():
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["text"] = (json or {}).get("text", [])
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"success": True, "result": {"data": [[0.25] * DIMENSION]}},
        )

    encoder = RemoteDenseEncoder("acct", "token", "fp")
    with patch.object(httpx, "post", side_effect=fake_post):
        vectors = encoder.encode(["My phone is +91 9876543210 and UPI test@okaxis, landlord kept deposit"])

    assert vectors.shape == (1, DIMENSION)
    sent = captured["text"][0]
    assert "9876543210" not in sent and "[PHONE]" in sent
    assert "test@okaxis" not in sent and "[UPI_ID]" in sent
    assert "landlord kept deposit" in sent


def test_citation_validator_allows_effective_date_year():
    rec = SimpleNamespace(
        id="legal:23:karnataka-rent-act-1999:india-code-ka-2001-act-34:Section 27",
        document="karnataka-rent-act-1999",
        version=23,
        title="The Karnataka Rent Act, 1999",
        provision="Section 27",
        kind="act",
        excerpt="27. Protection of tenants against eviction.",
        heading="Protection of tenants against eviction",
        first_page=26,
        last_page=26,
        effective_date="2001-12-31",
        verification="verified_provision",
        amendment=None,
    )
    validator = CitationValidator({rec.id: rec})
    assert validator.check_text("The Karnataka Rent Act, 1999 took effect in 2001.", [rec])
