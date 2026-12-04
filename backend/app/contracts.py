from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

Language = Literal["en", "kn"]


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    language: Language


class ScenarioResponse(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["knowledge_not_configured"] = "knowledge_not_configured"
    language: Language
    evidence: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    schema_version: int
    knowledge_status: Literal["not_configured"] = "not_configured"
