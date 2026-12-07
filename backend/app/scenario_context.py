"""Local-only scenario context. Free text is excluded at the boundary."""
from dataclasses import dataclass
from typing import Literal

from .retrieval import COVERAGE_RULES
from .retrieval_lexical import normalize

Issue = Literal["reported_physical_assault", "reported_unpaid_wages"]


@dataclass(frozen=True)
class ScenarioContext:
    language: Literal["en", "kn"]
    possible_issues: tuple[Issue, ...]


def prepare_scenario_context(text: str, language: Literal["en", "kn"]) -> ScenarioContext:
    """Emit closed labels only. They are tentative routing cues, never factual findings."""
    normalized = " ".join(normalize(text).split())
    issues: list[Issue] = []
    for pattern, domain, _ in COVERAGE_RULES:
        if pattern.search(normalized):
            if domain == 1:
                issues.append("reported_physical_assault")
            elif domain == 4:
                issues.append("reported_unpaid_wages")
    return ScenarioContext(language, tuple(issues))
