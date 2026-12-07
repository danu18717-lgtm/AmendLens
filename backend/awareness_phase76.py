"""Measure the structured contract offline against approved and synthetic prompts."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
from time import perf_counter

from backend.app.awareness import Awareness
from backend.app.awareness_language import normalized_request
from backend.app.contracts import ScenarioRequest
from backend.app.database import default_database
from backend.app.llm_providers import Settings
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.retrieval_api import RetrievalRuntime
from backend.awareness_phase73 import peak_memory, timings
from backend.awareness_phase75 import evaluate, read, summarize
from backend.generation_phase71 import wire


async def structured_cases(retrieval, classifier, fixtures):
    service = Awareness(Settings())
    corpus = retrieval.corpus.evidence
    sources = {item.id: item for item in corpus}
    output = []
    for case in fixtures:
        start = perf_counter()
        request = ScenarioRequest(text=case["query"], language=case["language"])
        prepared = normalized_request(request)
        found = retrieval.search(prepared.text, prepared.language, 5, classifier, mode="hybrid_guided")
        structured, diagnostic = await service.explain(request, found, corpus, prepared=prepared, structured=True)
        total_ms = (perf_counter() - start) * 1000
        before, _ = await service.explain(request, found, corpus, prepared=prepared)
        kinds = {section.kind for section in structured.sections}
        prose = " ".join(claim.text for claim in structured.claims).casefold()
        required = set(case["evidence"])
        actual = {source.id for source in structured.evidence}
        checks = {
            "route": (structured.status, structured.language, structured.question_intent) ==
                     (case["status"], case["language"], case["intent"]),
            "adaptation": set(case["sections"]) <= kinds and not kinds.intersection(case["omit"]),
            "evidence": required <= actual and (bool(required) or not actual) and actual == set(before.evidence_ids),
            "verbatim": all(source.id in sources and sources[source.id].excerpt == source.excerpt and
                            sources[source.id].source_hash == source.source_hash for source in structured.evidence),
            "content": all(term.casefold() in prose for term in case["contains"]) and
                       all(term.casefold() not in prose for term in case.get("excludes", ())),
            "presentation": all(source.id not in prose and source.excerpt.strip().casefold() not in prose
                                for source in structured.evidence if len(source.excerpt.strip()) >= 12),
            "provider_boundary": diagnostic.attempts == 0,
        }
        output.append({
            "id": case["id"], "checks": checks, "legacy_bytes": len(before.model_dump_json().encode("utf-8")),
            "structured_bytes": len(structured.model_dump_json(exclude_none=True).encode("utf-8")),
            "structured_total_ms": total_ms, "projection_ms": diagnostic.structure_ms,
            "response": structured.model_dump(exclude_none=True),
        })
    return output


def structured_metrics(rows):
    result = {key: timings([row[key] for row in rows]) for key in ("structured_total_ms", "projection_ms")}
    for key in ("legacy_bytes", "structured_bytes"):
        stats = timings([row[key] for row in rows])
        result[key] = {"median": stats["median_ms"], "p95": stats["p95_ms"]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    frozen = read("generation_phase71_cases.json")
    digest = sha256(wire(frozen).encode()).hexdigest()
    if digest != read("generation_phase71_retrieval.json")["cases_sha256"]:
        raise ValueError("Frozen benchmark hash mismatch")
    bilingual = read("awareness_phase75_v1.json")
    fixtures = read("awareness_phase76_v1.json")
    runtime = RetrievalRuntime(default_database())
    try:
        runtime.initialize()
        retrieval = runtime.service
        if runtime.model_status != "ready" or len(retrieval.corpus.evidence) != 2381:
            raise ValueError("Verified 2,381-chunk index required")
        classifier = LocalDomainClassifier(Path(os.environ["AMENDLENS_MODEL_DIR"]))
        for language, text in (("en", "Show Article 12"), ("kn", "ಅನುಚ್ಛೇದ 12 ತೋರಿಸಿ")):
            retrieval.search(text, language, 5, classifier, mode="hybrid_guided")
        frozen_rows = asyncio.run(evaluate(retrieval, classifier, frozen, frozen=True))
        bilingual_rows = asyncio.run(evaluate(retrieval, classifier, bilingual["cases"]))
        structured_rows = asyncio.run(structured_cases(retrieval, classifier, fixtures["cases"]))
        comparison = structured_metrics(structured_rows)
        result = {
            "frozen_sha256": digest, "evaluation_version": fixtures["version"], "external_provider_calls": 0,
            "corpus": retrieval.corpus.fingerprint, "peak_process_memory_bytes": peak_memory(),
            "frozen_timings": summarize(frozen_rows), "bilingual_timings": summarize(bilingual_rows),
            "structured_metrics": comparison, "frozen": frozen_rows, "bilingual": bilingual_rows,
            "structured": structured_rows,
        }
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rows = [*frozen_rows, *bilingual_rows, *structured_rows]
        failures = {row["id"]: [key for key, passed in row["checks"].items() if not passed]
                    for row in rows if not all(row["checks"].values())}
        print(json.dumps({"frozen": result["frozen_timings"]["total"], **comparison,
                          "peak_process_memory_bytes": result["peak_process_memory_bytes"]}, indent=2))
        print(f"{len(rows) - len(failures)}/{len(rows)} passed; failures: {failures}")
        if failures:
            raise SystemExit(1)
    finally:
        runtime.close()


if __name__ == "__main__":
    main()
