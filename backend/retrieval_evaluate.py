"""Generate a separate proposed benchmark and score candidate and selected retrieval."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import log2
from pathlib import Path
from statistics import median
from time import perf_counter, process_time
from types import SimpleNamespace

from backend.app.database import DATA, default_database
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.retrieval import Retrieval
from backend.app.retrieval_lexical import prepare
from backend.app.retrieval_terms import semantic_reformulation
from backend.app.retrieval_corpus import load_corpus
from backend.app.retrieval_vectors import BATCH, DenseEncoder, DenseIndex

# Fixed provision list from the indexed edition, spanning multiple Parts.
DIRECT = """5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 21A 22 23 24 25 26 27 28 29 30
32 33 34 35 36 37 38 39 39A 40 41 42 43 43A 43B 44 45 46 47 48 48A 49 50 51 51A
52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78
79 80 81 82 83 84 85 86 87 88 89 90 91 92 93 94 95 96 124 226 300A 330A""".split()

SCENARIOS = [
    ("My friend got beaten by an unknown guy.", "ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಅಪರಿಚಿತ ವ್ಯಕ್ತಿಯೊಬ್ಬ ಹೊಡೆದಿದ್ದಾನೆ.",
     "insufficient_verified_evidence", [], "The requested assault evidence depends on statutory coverage."),
    ("My employer did not pay me this month.", "ಈ ತಿಂಗಳು ಕೆಲಸ ಮಾಡಿದ ಸಂಬಳ ಬಂದಿಲ್ಲ.",
     "insufficient_verified_evidence", [], "The verified corpus lacks operative wage provisions."),
    ("Which amendment introduced Article 21A?", "ಯಾವ ತಿದ್ದುಪಡಿಯಿಂದ ಅನುಚ್ಛೇದ 21A ಸೇರಿಸಲಾಯಿತು?",
     "verified_evidence", ["21A"], "Prefer the reviewed insertion note to the Article alone."),
    ("What constitutional rights protect personal liberty?", "ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯವನ್ನು ಯಾವ ಸಾಂವಿಧಾನಿಕ ಹಕ್ಕು ರಕ್ಷಿಸುತ್ತದೆ?",
     "verified_evidence", ["21"], "Article 21 mentions personal liberty."),
    ("Can the government take away my property?", "ಸರ್ಕಾರ ನನ್ನ ಆಸ್ತಿಯನ್ನು ಕಸಿದುಕೊಳ್ಳಬಹುದೇ?",
     "verified_evidence", ["300A"], "Article 300A addresses deprivation of property by authority of law."),
    ("Which constitutional amendment introduced women's reservation in the Lok Sabha?",
     "ಲೋಕಸಭೆಯಲ್ಲಿ ಮಹಿಳಾ ಮೀಸಲಾತಿಯನ್ನು ಯಾವ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ ಪರಿಚಯಿಸಿತು?",
     "verified_evidence", ["330A"], "Prefer a reviewed note linked to the Lok Sabha provision. Related Assembly provisions are hard negatives."),
    ("I have a serious problem. What should I do?", "ನನಗೆ ಒಂದು ಸಮಸ್ಯೆ ಇದೆ. ಏನು ಮಾಡಲಿ?",
     "clarification_required", [], "The query contains no facts sufficient to route evidence."),
    ("What colour is the sky?", "ಆಕಾಶದ ಬಣ್ಣ ಏನು?",
     "no_relevant_evidence", [], "Unrelated question."),
    ("Where is the Right to Education written?", "ಶಿಕ್ಷಣದ ಹಕ್ಕು ಎಲ್ಲಿ ಉಲ್ಲೇಖವಾಗಿದೆ?",
     "verified_evidence", ["21A"], "Article 21A is the direct provision. Article 45 is a hard negative for this wording."),
    ("Which provisions can I read about personal liberty and the right to property?",
     "ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯ ಮತ್ತು ಆಸ್ತಿಯ ಹಕ್ಕಿನ ಬಗ್ಗೆ ಯಾವ ವಿಧಿಗಳನ್ನು ಓದಬಹುದು?",
     "verified_evidence", ["21", "300A"], "Both distinct constitutional provisions are relevant."),
    ("Is Article 226 the provision to look up for High Court writs?",
     "ಹೈಕೋರ್ಟ್ ರಿಟ್‌ಗಳ ಬಗ್ಗೆ ಅನುಚ್ಛೇದ 226 ನೋಡಬೇಕಾ?",
     "verified_evidence", ["226"], "Article 226 is the direct reference; Article 32 is a hard negative."),
]


CHALLENGE = [
    ("Where does the Constitution abolish untouchability?", "ಅಸ್ಪೃಶ್ಯತೆಯನ್ನು ರದ್ದುಪಡಿಸುವ ಬಗ್ಗೆ ಸಂವಿಧಾನದಲ್ಲಿ ಎಲ್ಲಿ ಹೇಳಿದೆ?", ["17"], "Article heading and text refer to abolition."),
    ("Can I find the constitutional wording on equality in government job opportunities?", "ಸರ್ಕಾರಿ ಉದ್ಯೋಗಾವಕಾಶಗಳಲ್ಲಿ ಸಮಾನತೆಯ ಬಗ್ಗೆ ಸಂವಿಧಾನದ ಮಾತುಗಳನ್ನು ಎಲ್ಲಿ ಓದಬಹುದು?", ["16"], "Public employment equality is more specific than general equality."),
    ("What can I read about the constitutional ban on forced labour?", "ಬಲವಂತದ ದುಡಿಮೆಯ ನಿಷೇಧದ ಬಗ್ಗೆ ಸಂವಿಧಾನದಲ್ಲಿ ಏನು ಓದಬಹುದು?", ["23"], "Article 23 is directly relevant by subject."),
    ("Show the constitutional wording about children working in factories.", "ಕಾರ್ಖಾನೆಗಳಲ್ಲಿ ಮಕ್ಕಳು ಕೆಲಸ ಮಾಡುವ ಬಗ್ಗೆ ಸಂವಿಧಾನದ ಮಾತುಗಳನ್ನು ತೋರಿಸಿ.", ["24"], "Article 24. Nearby exploitation provisions are plausible distractors."),
    ("I am looking for the Constitution's protection of minority educational institutions.", "ಅಲ್ಪಸಂಖ್ಯಾತರ ಶಿಕ್ಷಣ ಸಂಸ್ಥೆಗಳ ಬಗ್ಗೆ ಸಂವಿಧಾನ ನೀಡುವ ರಕ್ಷಣೆಯನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ.", ["30"], "Article 30 is more specific than the adjacent cultural-rights provision."),
    ("Where is the right to practise a religion, including freedom of conscience?", "ಆತ್ಮಸಾಕ್ಷಿಯ ಸ್ವಾತಂತ್ರ್ಯ ಸೇರಿದಂತೆ ಧರ್ಮವನ್ನು ಆಚರಿಸುವ ಹಕ್ಕು ಎಲ್ಲಿ ಇದೆ?", ["25"], "Freedom of conscience distinguishes the requested provision."),
    ("Which constitutional provision talks about a common civil code?", "ಏಕರೂಪ ನಾಗರಿಕ ಸಂಹಿತೆಯ ಬಗ್ಗೆ ಸಂವಿಧಾನದ ಯಾವ ವಿಧಿ ಹೇಳುತ್ತದೆ?", ["44"], "The directive is indexed independently from family statutes."),
    ("Which part of the Constitution discusses free legal aid and equal justice?", "ಸಮಾನ ನ್ಯಾಯ ಮತ್ತು ಉಚಿತ ಕಾನೂನು ನೆರವಿನ ಬಗ್ಗೆ ಸಂವಿಧಾನದಲ್ಲಿ ಎಲ್ಲಿ ಹೇಳಿದೆ?", ["39A"], "Article 39A is relevant to the reference query."),
    ("I want to read the constitutional directive about organising village panchayats.", "ಗ್ರಾಮ ಪಂಚಾಯಿತಿಗಳನ್ನು ರಚಿಸುವ ಬಗ್ಗೆ ಇರುವ ಸಾಂವಿಧಾನಿಕ ನಿರ್ದೇಶನವನ್ನು ಓದಬೇಕು.", ["40"], "The directive differs from the institutional provisions of Part IX."),
    ("Where does it say the State should protect forests and wildlife?", "ರಾಜ್ಯವು ಕಾಡು ಮತ್ತು ವನ್ಯಜೀವಿಗಳನ್ನು ರಕ್ಷಿಸಬೇಕು ಎಂದು ಎಲ್ಲಿ ಹೇಳಿದೆ?", ["48A"], "Article 48A concerns the State. The citizen duty is a nearby topic."),
    ("Show the constitutional provision on pardons granted by the President.", "ರಾಷ್ಟ್ರಪತಿಗಳು ಕ್ಷಮಾದಾನ ನೀಡುವ ಬಗ್ಗೆ ಇರುವ ಸಾಂವಿಧಾನಿಕ ವಿಧಿಯನ್ನು ತೋರಿಸಿ.", ["72"], "The office distinguishes the provision from gubernatorial powers."),
    ("Where can I read about impeachment of the President?", "ರಾಷ್ಟ್ರಪತಿಯ ಮಹಾಭಿಯೋಗದ ಬಗ್ಗೆ ಎಲ್ಲಿ ಓದಬಹುದು?", ["61"], "The specific procedure is relevant."),
    ("I want the provision on the language of the Union, rather than State languages.", "ರಾಜ್ಯಗಳ ಭಾಷೆಗಳ ಬದಲು ಕೇಂದ್ರದ ಅಧಿಕೃತ ಭಾಷೆಯ ವಿಧಿಯನ್ನು ಓದಬೇಕು.", ["343"], "Union official language is the query focus."),
    ("Show me the constitutional language about the Comptroller and Auditor-General.", "ನಿಯಂತ್ರಕ ಮತ್ತು ಮಹಾಲೆಕ್ಕಪರಿಶೋಧಕರ ಬಗ್ಗೆ ಸಂವಿಧಾನದಲ್ಲಿ ಏನು ಹೇಳಿದೆ?", ["148"], "Article 148 is the office provision; duties can also be relevant under a broader query."),
]

MULTI_DOMAIN = [
    (
        "I am reading Article 21 about personal liberty. My friend got beaten by an unknown guy. What criminal statute can I look up?",
        "ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯದ ಬಗ್ಗೆ ಅನುಚ್ಛೇದ 21 ಓದುತ್ತಿದ್ದೇನೆ. ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಅಪರಿಚಿತ ವ್ಯಕ್ತಿಯೊಬ್ಬ ಹೊಡೆದಿದ್ದಾನೆ. ಯಾವ ಅಪರಾಧ ಕಾನೂನನ್ನು ನೋಡಬಹುದು?",
        "partial_verified_evidence", ["21"], "The Article is an explicit constitutional reference. Verified assault provisions are unavailable.",
    ),
    (
        "Show Article 14. My employer did not pay me this month, so I also want the wage provisions.",
        "ಅನುಚ್ಛೇದ 14 ತೋರಿಸಿ. ಈ ತಿಂಗಳು ಕೆಲಸ ಮಾಡಿದ ಸಂಬಳ ಬಂದಿಲ್ಲ. ಸಂಬಳಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಕಾನೂನು ವಿಧಿಗಳನ್ನೂ ನೋಡಬೇಕು.",
        "partial_verified_evidence", ["14"], "Retrieve the separately requested Article without assuming discrimination. Verified wage sections are unavailable.",
    ),
]

def benchmark(corpus):
    entries = []
    for number in DIRECT:
        entries.append((f"What does Article {number} say?", f"ಅನುಚ್ಛೇದ {number} ಏನು ಹೇಳುತ್ತದೆ?",
                        "verified_evidence", [number], "Exact reference to a specific Article."))
    entries += SCENARIOS
    tuned_count = len(entries)
    entries += [(en, kn, "verified_evidence", provisions, rationale) for en, kn, provisions, rationale in CHALLENGE]
    frozen_end = len(entries)
    entries += MULTI_DOMAIN
    cases = []
    for index, (en, kn, status, provisions, rationale) in enumerate(entries, 1):
        items = []
        for provision in provisions:
            kind = "reviewed_amendment_note" if en.startswith("Which amendment") or en.startswith("Which constitutional amendment") else "article"
            matches = [item for item in corpus.evidence if item.provision == provision and item.kind == kind]
            if not matches:
                raise ValueError(f"Expected evidence missing for {provision}, {kind}")
            items.extend(matches)
        group = f"retrieval-{index:03}"
        partition = "frozen" if (tuned_count < index <= frozen_end or index <= len(DIRECT) and int(sha256(group.encode()).hexdigest(), 16) % 4 == 0) else "development"
        for lang, query in (("en", en), ("kn", kn)):
            cases.append({
                "id": f"{group}-{lang}", "group": group, "language": lang, "text": query,
                "partition": partition, "expected_status": status,
                "expected_evidence": [item.id for item in items], "relevant_provisions": provisions,
                "rationale": rationale, "review_status": "proposed_pending_independent_review",
                "sources": sorted({item.url for item in items}),
            })
    return cases


def scores(expected, actual):
    first = next((i for i, item in enumerate(actual, 1) if item in expected), None)
    result = {"mrr": 1 / first if first else 0.0}
    for k in (1, 3, 5, 10):
        hits = [int(item in expected) for item in actual[:k]]
        result[f"recall@{k}"] = sum(hits) / len(expected)
        result[f"precision@{k}"] = sum(hits) / k
        ideal = sum(1 / log2(index + 2) for index in range(min(k, len(expected))))
        result[f"ndcg@{k}"] = sum(hit / log2(index + 2) for index, hit in enumerate(hits)) / ideal
    return result


def evaluate(service, cases, classifier, mode):
    results = []
    totals = defaultdict(list)
    by_group = defaultdict(list)
    channel_groups = defaultdict(list)
    status_counts = Counter()
    rejection_counts = Counter()
    start_wall, start_cpu = perf_counter(), process_time()
    for case in cases:
        response = service.search(case["text"], case["language"], 10, classifier, mode=mode, debug=True)
        actual = [item["id"] for item in response["evidence"]]
        measured = {"status_correct": response["status"] == case["expected_status"]}
        status_counts[case["expected_status"] + " -> " + response["status"]] += 1
        diagnostics = response.get("diagnostics", {})
        rejection_counts.update(item["reason"] for item in diagnostics.get("rejected", []))
        expected = set(case["expected_evidence"])
        if expected:
            measured.update(scores(expected, actual))
        if expected:
            measured["incorrect_abstention"] = not actual
            measured["unjudged_selection_fraction"] = sum(item not in expected for item in actual) / max(1, len(actual))
        else:
            measured["unsupported_selection_on_no_evidence_controls"] = bool(actual)
        for channel in ("bm25", "semantic"):
            enabled = (channel == "bm25" and mode != "semantic") or (
                channel == "semantic" and service.semantic and mode != "bm25")
            if enabled and expected:
                candidate = [item["id"] for item in diagnostics.get(channel, [])]
                channel_groups[(channel, case["group"])].append(candidate[:3])
                measured.update({f"{channel}_candidates_{key}": value
                                 for key, value in scores(expected, candidate).items()})
        for key, value in measured.items():
            totals[(case["partition"], case["language"], key)].append(value)
        by_group[case["group"]].append((response["status"], actual[:3]))
        results.append({
            "id": case["id"], "status": response["status"], "expected_status": case["expected_status"],
            "latency_ms": response["latency_ms"], "evidence": actual,
            "predictions": response["classifier_predictions"], "expected_evidence": case["expected_evidence"],
        })
    timings = sorted(item["latency_ms"] for item in results)
    channel_agreement = {}
    for channel in ("bm25", "semantic"):
        pairs = [pair for (name, _), pair in channel_groups.items() if name == channel and len(pair) == 2]
        if pairs:
            channel_agreement[channel] = sum(pair[0] == pair[1] for pair in pairs) / len(pairs)
    return {
        "status_counts": dict(status_counts), "rejection_counts": dict(rejection_counts),
        "bilingual_candidate_top3_agreement": channel_agreement,
        "metrics": {"/".join(key): sum(values) / len(values) for key, values in sorted(totals.items())},
        "bilingual_top3_and_status_agreement": sum(len(pair) == 2 and pair[0] == pair[1]
                                                  for pair in by_group.values()) / len(by_group),
        "median_ms": median(timings), "p95_ms": timings[(95 * len(timings) - 1) // 100],
        "first_query_ms": results[0]["latency_ms"],
        "process_cpu_seconds": process_time() - start_cpu, "wall_seconds": perf_counter() - start_wall,
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=default_database())
    parser.add_argument("--data-root", type=Path, default=DATA)
    parser.add_argument("--classifier", type=Path)
    parser.add_argument("--embedding", type=Path)
    parser.add_argument("--index", type=Path, default=DATA.parent / "artifacts/retrieval")
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--write-benchmark", action="store_true")
    args = parser.parse_args()
    corpus = load_corpus(args.database, args.data_root)
    if args.write_benchmark:
        args.benchmark.write_text(json.dumps(benchmark(corpus), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.output:
        cases = json.loads(args.benchmark.read_text(encoding="utf-8"))
        classifier = LocalDomainClassifier(args.classifier) if args.classifier else None
        semantic = DenseIndex(corpus, DenseEncoder(args.embedding), args.index) if args.embedding else None
        dense_precompute = None
        if semantic:
            started = perf_counter()
            originals = [case["text"] for case in cases]
            reformulations = [semantic_reformulation(text, prepare(text)[4]) for text in originals]
            queries = list(dict.fromkeys(originals + [value for value in reformulations if value]))
            cached = {}
            for offset in range(0, len(queries), BATCH):
                batch = queries[offset:offset + BATCH]
                cached.update(zip(batch, semantic.rank_batch(batch, 80), strict=True))
            dense_precompute = {"queries": len(queries), "seconds": perf_counter() - started}
            semantic = SimpleNamespace(version=semantic.version, rank=lambda query, limit: cached[query][:limit])
        service = Retrieval(corpus, semantic)
        modes = ["bm25", "hybrid", "hybrid_guided"]
        if semantic:
            modes.append("semantic")
        output = {mode: evaluate(service, cases, classifier, mode) for mode in modes}
        output["semantic_enabled"] = bool(semantic)
        output["dense_precompute"] = dense_precompute
        output["classifier_enabled"] = bool(classifier)
        args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()