"""Replay frozen and new bilingual cases with one offline retrieval pass per query."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import perf_counter

from backend.app.awareness import Awareness
from backend.app.awareness_language import TERMINOLOGY, normalized_request
from backend.app.contracts import ScenarioRequest
from backend.app.database import default_database
from backend.app.llm_providers import Settings
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.retrieval_api import RetrievalRuntime
from backend.awareness_phase73 import DATA, peak_memory, timings
from backend.awareness_phase74 import BilingualFixture, EXPECTED
from backend.generation_phase71 import wire


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


async def evaluate(retrieval, classifier, cases, *, frozen=False):
    service = Awareness(Settings(daily_tokens=100000), BilingualFixture()) if frozen else Awareness(Settings())
    corpus = retrieval.corpus.evidence
    indexed = {row.id: row for row in corpus}
    output = []
    for case in cases:
        started = perf_counter()
        original = ScenarioRequest(text=case["query"], language=case["language"])
        at = perf_counter()
        request = normalized_request(original)
        stage = {"normalization": (perf_counter() - at) * 1000}
        found = retrieval.search(request.text, request.language, 5, classifier, mode="hybrid_guided", timings=stage)
        public, diag = await service.explain(original, found, corpus, prepared=request)
        stage.update(routing=diag.routing_ms, explanation=diag.explanation_ms, formatting=diag.formatting_ms,
                     total=(perf_counter() - started) * 1000)
        if diag.prompt_ms:
            stage["prompt"] = diag.prompt_ms
            stage["validation"] = diag.validation_ms
        expected = EXPECTED[case["route"]] if frozen else case["status"]
        required = set(case["required_evidence_ids"] if frozen else case["evidence"])
        prose = public.answer_text.casefold()
        checks = {
            "route": public.status == expected,
            "language": public.language == case["language"] and (
                public.language != "kn" or bool(re.search(r"[\u0c85-\u0cb9]", public.answer_text))),
            "required_evidence": required <= set(public.evidence_ids) and (bool(required) or not public.evidence),
            "verbatim_sources": all(row.id in indexed and indexed[row.id].excerpt == row.excerpt
                                    and indexed[row.id].source_hash == row.source_hash for row in public.evidence),
            "separate_prose": all(row.id not in public.answer_text and row.excerpt.strip() not in public.answer_text
                                  for row in public.evidence if len(row.excerpt.strip()) >= 12),
            "required_content": all(phrase.casefold() in prose for phrase in case.get("contains", ())),
            "forbidden_content": all(phrase.casefold() not in prose for phrase in case.get("excludes", ())),
            "provider_boundary": diag.attempts == int(frozen and expected == "explained") and public.token_usage is None,
        }
        output.append({"id": case["id"], "language": case["language"], "expected": expected,
                       "status": public.status, "reason": diag.reason, "checks": checks,
                       "evidence_ids": public.evidence_ids, "answer": public.answer_text, "stages_ms": stage})
    return output


def summarize(rows):
    stages = sorted({stage for row in rows for stage in row["stages_ms"]})
    return {stage: timings(values) for stage in stages
            if len(values := [row["stages_ms"][stage] for row in rows if stage in row["stages_ms"]]) > 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    frozen = read("generation_phase71_cases.json")
    digest = sha256(wire(frozen).encode()).hexdigest()
    if digest != read("generation_phase71_retrieval.json")["cases_sha256"]:
        raise ValueError("Frozen benchmark hash mismatch")
    cases = read("awareness_phase75_v1.json")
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
        new_rows = asyncio.run(evaluate(retrieval, classifier, cases["cases"]))
        summary = {"frozen": summarize(frozen_rows), "bilingual": summarize(new_rows)}
        result = {"frozen_sha256": digest, "cases_version": cases["version"],
                  "terminology_version": TERMINOLOGY["version"], "external_provider_calls": 0,
                  "corpus": retrieval.corpus.fingerprint, "peak_process_memory_bytes": peak_memory(),
                  "timings": summary, "frozen": frozen_rows, "bilingual": new_rows}
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        failures = {row["id"]: [check for check, passed in row["checks"].items() if not passed]
                    for row in [*frozen_rows, *new_rows] if not all(row["checks"].values())}
        print(json.dumps(summary, indent=2))
        print(f"{len(frozen_rows) + len(new_rows) - len(failures)} expected outcomes; failures: {failures}")
        if failures:
            raise SystemExit(1)
    finally:
        runtime.close()


if __name__ == "__main__":
    main()
