"""Evaluation adapter translating structured dataset records into AmendLens API payloads."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from .contracts import AwarenessConversationRequest, ConversationTurn


@dataclass(frozen=True)
class AdaptedDatasetRecord:
    query_id: str
    scenario_id: str
    category: str
    legal_domain: str
    expected_intent: str
    dataset_language: str
    api_language: str
    request: AwarenessConversationRequest
    reference_reply: str
    reply_language: str
    reply_review_status: str
    legal_evidence_status: str


def adapt_history(raw_history: list[Any] | None) -> list[str | ConversationTurn]:
    """Convert dataset {'role', 'content'} turns into validated ConversationTurn objects."""
    adapted: list[str | ConversationTurn] = []
    for entry in raw_history or ():
        if isinstance(entry, str) and entry.strip():
            adapted.append(entry.strip())
        elif isinstance(entry, dict) and entry.get("role") in {"user", "assistant"} and isinstance(entry.get("content"), str):
            content = entry["content"].strip()
            if content:
                adapted.append(ConversationTurn(role=entry["role"], content=content))
    return adapted[-12:]


def adapt_record(record: dict[str, Any]) -> AdaptedDatasetRecord:
    """Adapt a development dataset record to the backward-compatible /api/awareness/structured schema."""
    raw_lang = str(record.get("language", "en"))
    api_lang = "kn" if raw_lang in {"kn", "kn-Latn"} else "en"
    req = AwarenessConversationRequest(
        text=str(record["query"]),
        language=api_lang,
        history=adapt_history(record.get("history")),
    )
    return AdaptedDatasetRecord(
        query_id=str(record["query_id"]),
        scenario_id=str(record["scenario_id"]),
        category=str(record["category"]),
        legal_domain=str(record["legal_domain"]),
        expected_intent=str(record["expected_intent"]),
        dataset_language=raw_lang,
        api_language=api_lang,
        request=req,
        reference_reply=str(record.get("reply", "")),
        reply_language=str(record.get("reply_language", api_lang)),
        reply_review_status=str(record.get("reply_review_status", "")),
        legal_evidence_status=str(record.get("legal_evidence_status", "")),
    )


def load_development_records(dataset_path: Path) -> list[AdaptedDatasetRecord]:
    lines = dataset_path.read_text(encoding="utf-8").splitlines()
    return [adapt_record(json.loads(line)) for line in lines if line.strip()]
