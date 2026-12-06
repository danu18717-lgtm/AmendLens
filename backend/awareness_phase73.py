"""Offline matched comparison of Phase 7.2 and Phase 7.3 awareness routing."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median, quantiles
import subprocess
import sys
from time import perf_counter
from types import ModuleType

from backend.app.awareness import Awareness, DECLARED_SCHEMA
from backend.app.awareness_context import input_estimate
from backend.app.contracts import ScenarioRequest
from backend.app.database import ROOT, default_database
from backend.app.llm_providers import Settings
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.retrieval_api import RetrievalRuntime
from backend.generation_phase71 import wire as benchmark_wire

BASELINE = "d038a9c1836ff48c280413ca4db23aa27c88a689"
DATA = ROOT / "data" / "evaluation"
ROUTES = {
    "verified_lookup": "lookup", "verified_excerpt": "excerpt", "provider_fallback": "explain",
    "clarification_required": "clarify", "insufficient_verified_evidence": "insufficient",
    "partial_verified_evidence": "partial", "no_relevant_evidence": "unrelated",
    "unsupported_legal_domain": "unsupported", "retrieval_unavailable": "unavailable",
}


def baseline_service():
    # Load the exact Git object in the application package for relative imports.
    name = "backend.app.awareness_phase72_baseline"
    module = ModuleType(name)
    sys.modules[name] = module
    source = subprocess.check_output(["git", "show", f"{BASELINE}:backend/app/awareness.py"], cwd=ROOT)
    exec(compile(source, f"{BASELINE}:backend/app/awareness.py", "exec"), module.__dict__)
    return module.Awareness(Settings())


def peak_memory():
    if sys.platform == "win32":
        return int(subprocess.check_output([
            "powershell.exe", "-NoProfile", "-Command",
            f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64",
        ]))
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def timings(values):
    return {"median_ms": round(median(values), 2),
            "p95_ms": round(quantiles(values, n=100, method="inclusive")[94], 2)}


async def measure(runtime, classifier, cases):
    retrieval = runtime.service
    corpus = retrieval.corpus.evidence
    by_id = {entry.id: entry for entry in corpus}
    services = (baseline_service(), Awareness(Settings()))
    output = []
    for index, case in enumerate(cases):
        params = ScenarioRequest(text=case["query"], language=case["language"])
        started = perf_counter()
        found = retrieval.search(params.text, params.language, 5, classifier, mode="hybrid_guided")
        retrieval_ms = (perf_counter() - started) * 1000
        row = {key: case[key] for key in ("id", "language", "route", "required_evidence_ids")}
        row["retrieval_ms"] = round(retrieval_ms, 2)
        for version in (index % 2, 1 - index % 2):
            started = perf_counter()
            public, diag = await services[version].explain(params, found, corpus)
            elapsed = (perf_counter() - started) * 1000
            required = set(case["required_evidence_ids"])
            preserved = required <= set(public.evidence_ids)
            verbatim = all(source.id in by_id and source.excerpt == by_id[source.id].excerpt
                           and source.source_hash == by_id[source.id].source_hash for source in public.evidence)
            route = ROUTES[public.status]
            packet = {"language": params.language, "evidence": [
                {key: source[key] for key in ("id", "excerpt", "language")}
                for source in found["evidence"] if source["document"] == "constitution-en"
            ]}
            estimated = (getattr(diag, "estimated_input_tokens", None) if version else
                         input_estimate("disabled", packet, DECLARED_SCHEMA)) if route == "explain" else 0
            row["after" if version else "before"] = {
                "route": route, "reason": diag.reason, "required_preserved": preserved,
                "record_excerpts_verbatim": verbatim,
                "required_citations_in_answer": all(key in public.answer_text for key in required),
                "evidence_ids": public.evidence_ids,
                "total_ms": round(retrieval_ms + elapsed, 2), "awareness_ms": round(elapsed, 2),
                "estimated_input": estimated,
                "answer_text": public.answer_text,
            }
            assert diag.attempts == 0 and public.token_usage is None
        output.append(row)
    return output


def summarize(rows, version):
    positives = [row for row in rows if row["route"] == "explain"]
    negatives = [row for row in rows if row["route"] != "explain"]
    grounded = [row for row in negatives if row["required_evidence_ids"]]
    return {
        "cases": len(rows),
        "correct_routes": sum(row["route"] == row[version]["route"] for row in rows),
        "unnecessary_candidates": [sum(row[version]["route"] == "explain" for row in negatives), len(negatives)],
        "incorrect_bypasses": [sum(row[version]["route"] != "explain" for row in positives), len(positives)],
        "required_evidence_preserved": sum(row[version]["required_preserved"] for row in rows if row["required_evidence_ids"]),
        "required_evidence_cases": sum(bool(row["required_evidence_ids"]) for row in rows),
        "deterministic_citation_checks": [
            sum(row[version]["required_citations_in_answer"] and row[version]["record_excerpts_verbatim"]
                and row[version]["route"] == row["route"] for row in grounded), len(grounded)],
        "estimated_input": sum(row[version]["estimated_input"] or 0 for row in rows),
        "total_latency": timings([row[version]["total_ms"] for row in rows]),
        "awareness_latency": timings([row[version]["awareness_ms"] for row in rows]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    frozen = DATA / "generation_phase71_cases.json"
    cases = json.loads(frozen.read_text(encoding="utf-8"))
    digest = sha256(benchmark_wire(cases).encode()).hexdigest()
    snapshot = json.loads((DATA / "generation_phase71_retrieval.json").read_text(encoding="utf-8"))
    if digest != snapshot["cases_sha256"]:
        raise ValueError("Frozen Phase 7.1 cases changed")
    cases.extend(json.loads((DATA / "awareness_phase73_cases.json").read_text(encoding="utf-8")))
    runtime = RetrievalRuntime(default_database())
    try:
        runtime.initialize()
        classifier = LocalDomainClassifier(Path(os.environ["AMENDLENS_MODEL_DIR"]))
        if runtime.model_status != "ready" or len(runtime.service.corpus.evidence) != 2381:
            raise ValueError("Verified 2,381-chunk semantic index required")
        for language, query in (("en", "Show Article 12"), ("kn", "ಅನುಚ್ಛೇದ 12 ತೋರಿಸಿ")):
            runtime.service.search(query, language, 5, classifier, mode="hybrid_guided")
        rows = asyncio.run(measure(runtime, classifier, cases))
        summary = {group: {version: summarize(selected, version) for version in ("before", "after")}
                   for group, selected in (
                       ("all", rows), ("frozen", rows[:len(snapshot["rows"])]),
                       ("regression", rows[len(snapshot["rows"]):]),
                       *((language, [row for row in rows if row["language"] == language]) for language in ("en", "kn")),
                   )}
        result = {"baseline": BASELINE, "frozen_sha256": digest, "provider_calls": 0,
                  "corpus_fingerprint": runtime.service.corpus.fingerprint,
                  "embedding_version": runtime.service.semantic.version,
                  "peak_process_memory_bytes": peak_memory(), "summary": summary, "rows": rows}
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
    finally:
        runtime.close()


if __name__ == "__main__":
    main()
