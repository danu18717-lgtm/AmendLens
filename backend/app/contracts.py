from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Language = Literal["en", "kn"]
KnowledgeStatus = Literal["not_configured", "official_documents_available"]


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    language: Language


class ConversationTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


HistoryEntry = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)] | ConversationTurn


class AwarenessConversationRequest(ScenarioRequest):
    history: list[HistoryEntry] = Field(default_factory=list, max_length=12)


class ScenarioResponse(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["knowledge_not_configured"] = "knowledge_not_configured"
    language: Language
    evidence: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    schema_version: int
    knowledge_status: KnowledgeStatus = "not_configured"


class OfficialSource(BaseModel):
    id: str
    name: str
    url: str
    checked_on: date | None


class OfficialDocument(BaseModel):
    id: int
    document_key: str
    source_id: str
    title: str
    publisher: str
    official_url: str
    version: str
    edition_as_of: date | None
    publication_date: date | None
    publication_year: int | None
    retrieved_at: date
    sha256: str
    languages: list[str]
    amendments_through: int | None
    verified_on: date | None
    page_count: int
    review_page_count: int


class KnowledgeResponse(BaseModel):
    status: KnowledgeStatus
    analysis_available: Literal[False]
    last_verified_update: date | None
    sources: list[OfficialSource]
    documents: list[OfficialDocument]
