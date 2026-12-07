"""Shared provenance fields for the legacy and structured awareness contracts."""
from typing import Literal

from pydantic import BaseModel

from .contracts import Language

Status = Literal["verified_lookup", "verified_excerpt", "explained", "clarification_required",
                 "insufficient_verified_evidence", "partial_verified_evidence", "no_relevant_evidence",
                 "unsupported_legal_domain", "retrieval_unavailable", "provider_fallback"]


class EvidenceSource(BaseModel):
    id: str
    title: str
    document: str
    version: int
    provision: str
    kind: str
    excerpt: str
    language: Language
    verification: str
    url: str
    source_hash: str
    first_page: int
    last_page: int
    jurisdiction: str
    amendment: int | None = None
    effective_date: str | None = None


class OfficialReference(BaseModel):
    title: str
    official_url: str
    status: Literal["reference_only"] = "reference_only"
