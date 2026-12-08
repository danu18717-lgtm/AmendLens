"""Run the frozen Phase 7.1 cases with local evidence and an explicitly injected mock."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
from time import perf_counter

from backend.app.awareness import Awareness
from backend.app.contracts import ScenarioRequest
from backend.app.llm_providers import Completion, Settings, wire
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.database import default_database
from backend.app.retrieval_api import RetrievalRuntime
from backend.awareness_phase73 import DATA, peak_memory, timings
from backend.generation_phase71 import wire as benchmark_wire

FIXTURES = {
    ("21", "en"): "The text protects life and personal liberty. No person may lose either except under a procedure established by law.",
    ("21", "kn"): "ಈ ಅನುಚ್ಛೇದವು ಜೀವ ಮತ್ತು ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯವನ್ನು ರಕ್ಷಿಸುತ್ತದೆ. ಕಾನೂನಿನಲ್ಲಿ ನಿಗದಿಪಡಿಸಿದ ಕಾರ್ಯವಿಧಾನದ ಹೊರತಾಗಿ ಯಾರನ್ನೂ ಇವುಗಳಿಂದ ವಂಚಿಸಲಾಗುವುದಿಲ್ಲ.",
    ("21A", "en"): "The State must provide free and compulsory education to children aged six to fourteen, in the manner the State determines by law.",
    ("21A", "kn"): "ಆರರಿಂದ ಹದಿನಾಲ್ಕು ವರ್ಷದ ಮಕ್ಕಳಿಗೆ ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬೇಕು. ಅದನ್ನು ಹೇಗೆ ಒದಗಿಸಬೇಕು ಎಂಬುದನ್ನು ರಾಜ್ಯವು ಕಾನೂನಿನ ಮೂಲಕ ನಿರ್ಧರಿಸುತ್ತದೆ.",
    ("300A", "en"): "No person can be deprived of their property without authority of law.",
    ("300A", "kn"): "ಕಾನೂನಿನ ಅಧಿಕಾರವಿಲ್ಲದೆ ಯಾರನ್ನೂ ಅವರ ಆಸ್ತಿಯಿಂದ ವಂಚಿಸಲಾಗುವುದಿಲ್ಲ.",
}
EXPECTED = {
    "lookup": "verified_lookup", "explain": "explained", "partial": "partial_verified_evidence",
    "insufficient": "insufficient_verified_evidence", "clarify": "clarification_required",
    "unrelated": "no_relevant_evidence",
}


class BilingualFixture:
    name = "mock"
    model = "phase74-synthetic"

    async def complete(self, packet, schema, max_output):
        claims = []
        for row in packet["evidence"]:
            provision = row["id"].rsplit(":", 1)[-1]
            if prose := FIXTURES.get((provision, packet["language"])):
                claims.append({"text": prose, "source_id": row["id"], "excerpt": row["excerpt"].strip()})
        return Completion(wire({"status": "explained" if claims else "abstain",
                                "language": packet["language"], "claims": claims}))


async def evaluate(runtime, classifier, cases):
    # Isolate explanation correctness from the production pilot quota. The
    # fixture returns no provider usage, so every conservative reservation stays charged.
    mock = Awareness(Settings(daily_tokens=100000), BilingualFixture())
    disabled = Awareness(Settings())
    retrieval = runtime.service
    corpus = retrieval.corpus
    output = []
    for case in cases:
        request = ScenarioRequest(text=case["query"], language=case["language"])
        stages = {}
        started = perf_counter()
        result = retrieval.search(request.text, request.language, 5, classifier,
                                  mode="hybrid_guided", timings=stages)
        stages["retrieval_pipeline"] = (perf_counter() - started) * 1000
        public, diag = await mock.deliver(request, result, corpus)
        stages["total"] = (perf_counter() - started) * 1000
        stages["routing"], stages["prompt"], stages["validation"] = (
            diag.routing_ms, diag.prompt_ms, diag.validation_ms)
        fallback, disabled_diag = await disabled.deliver(request, result, corpus)
        structured, structured_diag = await disabled.deliver(request, result, corpus, structured=True)
        stages["citation_delivery"] = structured_diag.citation_validation_ms
        stages["claim_verification"] = structured_diag.claim_verification_ms
        stages["relationship_validation"] = structured_diag.relationship_validation_ms
        stages["safe_delivery"] = structured_diag.safe_delivery_ms
        assert disabled_diag.attempts == 0 and disabled_diag.prompt_ms == 0
        assert public.token_usage is None and fallback.token_usage is None
        required = set(case["required_evidence_ids"])
        output.append({
            "id": case["id"], "language": case["language"], "expected": EXPECTED[case["route"]],
            "status": public.status, "mock_attempts": diag.attempts, "reason": diag.reason,
            "required_evidence_preserved": required <= set(public.evidence_ids) & set(fallback.evidence_ids)
            & {source.id for source in structured.evidence},
            "citation_defects": sorted({defect for diagnostic in (diag, disabled_diag, structured_diag)
                                        for defect in diagnostic.citation_validation.defects}),
            "structured_status": structured.status,
            "mock_claim_fallback": diag.reason == "claim_verification_fallback",
            "disabled_status": fallback.status, "answer": public.answer_text,
            "claims": [claim.model_dump() for claim in public.claims], "stages_ms": stages,
        })
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--compare-threads", type=int, choices=range(1, 33),
                        help="Compare a four-prompt retrieval sample at a second PyTorch thread count.")
    args = parser.parse_args()
    cases = json.loads((DATA / "generation_phase71_cases.json").read_text(encoding="utf-8"))
    digest = sha256(benchmark_wire(cases).encode()).hexdigest()
    approved = json.loads((DATA / "generation_phase71_retrieval.json").read_text(encoding="utf-8"))
    if digest != approved["cases_sha256"]:
        raise ValueError("Frozen benchmark hash mismatch")
    runtime = RetrievalRuntime(default_database())
    try:
        runtime.initialize(constitution_only=True)
        classifier = LocalDomainClassifier(Path(os.environ["AMENDLENS_MODEL_DIR"]))
        if runtime.model_status != "ready" or len(runtime.service.corpus.evidence) != 2381:
            raise ValueError("Verified 2,381-chunk semantic index required")
        semantic = runtime.service.semantic
        import torch
        threads = torch.get_num_threads()
        sample = [case for case in cases if case["group"] in {"liberty", "property"}]
        for case in sample:
            runtime.service.search(case["query"], case["language"], 5, classifier, mode="hybrid_guided")
        rows = asyncio.run(evaluate(runtime, classifier, cases))
        stages = {stage: timings(samples) for stage in
                  ("classifier", "retrieval", "retrieval_pipeline", "routing", "prompt", "validation",
                   "citation_delivery", "claim_verification", "relationship_validation", "safe_delivery", "total")
                  if len(samples := [row["stages_ms"][stage] for row in rows
                                     if stage in row["stages_ms"] and
                                     (stage == "relationship_validation" or row["stages_ms"][stage] > 0)]) > 1}
        result = {"frozen_sha256": digest, "external_provider_calls": 0, "torch_threads": threads,
                  "embedding_version": semantic.version, "corpus": runtime.service.corpus.fingerprint,
                  "relationship_snapshot_ms": runtime.service.corpus.relationship_snapshot_ms,
                  "peak_process_memory_bytes": peak_memory(), "timings": stages, "rows": rows}
        if args.compare_threads:
            thread_runs = {}
            for count in dict.fromkeys((threads, args.compare_threads)):
                torch.set_num_threads(count)
                first = sample[0]
                runtime.service.search(first["query"], first["language"], 5, classifier, mode="hybrid_guided")
                measured = asyncio.run(evaluate(runtime, classifier, sample))
                thread_runs[count] = {
                    stage: timings([row["stages_ms"][stage] for row in measured])
                    for stage in ("classifier", "retrieval", "retrieval_pipeline")
                }
            result["thread_sample"] = thread_runs
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({key: value for key, value in result.items() if key != "rows"}, indent=2))
        failures = [row["id"] for row in rows if
                    (row["status"] != row["expected"] and not (
                        row["expected"] == "explained" and row["status"] == row["disabled_status"] == "provider_fallback"
                        and row["mock_claim_fallback"]))
                    or not row["required_evidence_preserved"]
                    or row["citation_defects"] or row["structured_status"] != row["disabled_status"]]
        print(f"{len(rows) - len(failures)}/{len(rows)} expected outcomes; failures: {failures}")
        if failures:
            raise SystemExit(1)
    finally:
        runtime.close()


if __name__ == "__main__":
    main()
