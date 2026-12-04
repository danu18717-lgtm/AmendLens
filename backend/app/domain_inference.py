"""Contract for a future externally supplied classifier. No implementation is registered."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class DomainScore:
    label_id: int
    score: float


@dataclass(frozen=True)
class DomainPrediction:
    model_version: str
    taxonomy_version: str
    labels: tuple[DomainScore, ...]


class LegalDomainClassifier(Protocol):
    def predict(self, text: str, language: str) -> DomainPrediction: ...
