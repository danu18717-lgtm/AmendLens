from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import hashlib
import json
import re
import subprocess
from dataset_validation import validate, grams, normalize
from dataset_importer import split_by_family, validate_family_splits

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def base_file(path):
    relative = path.relative_to(REPO).as_posix()
    return json.loads(subprocess.check_output(
        ["git", "show", f"e57f64b:{relative}"], cwd=REPO, encoding="utf-8",
    ))


def screen(groups, family):
    indexed = defaultdict(list)
    bilingual = []
    for gid, pair in groups.items():
        en, kn = (pair[l]["text"] for l in ("en", "kn"))
        if Counter(re.findall(r"\d+", en)) != Counter(re.findall(r"\d+", kn)):
            bilingual.append({"group_id": gid, "reason": "Literal numeral tokens differ; review equivalents written as words."})
        ratio = len(kn.split()) / len(en.split())
        if ratio < .25 or ratio > 2.5:
            bilingual.append({"group_id": gid, "reason": "Large word-count ratio; review for omission or expansion."})
        for language, row in pair.items():
            indexed[language].append((row["scenario_id"], gid, grams(normalize(row["text"]))))
    lexical = []
    for language, entries in indexed.items():
        for (sid, gid, a), (sid2, gid2, b) in combinations(entries, 2):
            if family[gid] == family[gid2] or not a or not b or 2 * min(len(a), len(b)) < .55 * (len(a) + len(b)):
                continue
            score = 2 * len(a & b) / (len(a) + len(b))
            if score >= .55:
                lexical.append({"language": language, "scenario_ids": [sid, sid2],
                                "group_ids": [gid, gid2], "lexical_dice": round(score, 3)})
    lexical.sort(key=lambda x: (-x["lexical_dice"], x["scenario_ids"]))
    return lexical, bilingual


def main():
    taxonomy_path = REPO / "legal_domains.json"
    taxonomy = read(taxonomy_path)
    assert taxonomy == base_file(taxonomy_path)
    checkpoint = ROOT / "amendlens_dataset_checkpoint38_v0.2.0.json"
    export = ROOT / "amendlens_colab_export_checkpoint38_v0.2.0.json"
    rows = read(checkpoint)
    assert rows == read(export)
    base = base_file(ROOT / "amendlens_dataset_checkpoint30_v0.2.0.json")
    assert len(base) == 1472 and rows[:1472] == base
    manifest = read(ROOT / "dataset_manifest_checkpoint38.json")
    for path, digest in manifest["sha256"].items():
        assert sha(REPO / path) == digest, path
    crosswalk = read(ROOT / "scenario_family_crosswalk.json")["group_to_family"]
    report = validate(rows, taxonomy, family_crosswalk=crosswalk)
    dist = report["pilot"]
    assert dist["records"] == 2000 and dist["records_by_language"] == {"en": 1000, "kn": 1000}
    assert not any(report["quality_checks"][k] for k in ("errors", "exact_duplicates", "near_duplicates"))
    assert dist["records_by_category"] == report["full_target_records_by_category"]
    assert len(crosswalk) == 1000 and set(crosswalk) == {r["group_id"] for r in rows}
    assert manifest["split"] is None
    groups = defaultdict(dict)
    families = defaultdict(set)
    provenance = Counter()
    for row in rows:
        assert row["review_status"] == "pending" and "split" not in row
        assert row["taxonomy_version"] == "0.2.0"
        if row["status"] == "out_of_scope":
            assert row["label_vector"] == [0] * 14 and row["supervision_mask"] == [1] * 14
        elif row["status"] == "clarification_required":
            assert row["labels"] is None and row["label_vector"] is None and row["supervision_mask"] is None
            assert row["clarification_question"].strip()
        gid = row["group_id"]
        families[row["scenario_family_id"]].add(gid)
        groups[gid][row["language"]] = row
        provenance[row["source"]] += 1
    assert all(set(pair) == {"en", "kn"} for pair in groups.values())
    validate_family_splits(split_by_family(rows))  # In-memory probe only.
    queue = read(ROOT / "DATASET_ANNOTATION_REVIEW_QUEUE.json")
    kinds = Counter()
    for item in queue["items"]:
        assert item["status"] == "pending" and item["reason"].strip() and item["group_ids"]
        assert set(item["group_ids"]) <= set(groups), item
        kinds[item["type"]] += 1
    lexical, bilingual = screen(groups, crosswalk)
    largest = sorted(((f, len(g)) for f, g in families.items()), key=lambda p: (-p[1], p[0]))[:15]
    metrics = {
        "record_counts": dist, "preserved_records": len(base), "new_records": len(rows) - len(base),
        "families": len(families), "multi_group_families": sum(len(g) > 1 for g in families.values()),
        "largest_families": [{"family_id": f, "groups": n} for f, n in largest],
        "queue_items": len(queue["items"]), "queue_type_counts": dict(sorted(kinds.items())),
        "record_counts_by_source": dict(sorted(provenance.items())), "approved_records": 0,
        "cross_family_lexical_threshold": .55, "cross_family_lexical_candidates": lexical,
        "bilingual_heuristic_flags": bilingual,
        "review_limit": "Semantic, Kannada equivalence and legal annotation adjudication remain pending.",
    }
    write("dataset_audit_final.json", metrics)
    report["final"] = report.pop("pilot")
    write("dataset_distribution_final.json", report)
    (ROOT / "amendlens_dataset_full_v0.2.0.json").write_bytes(checkpoint.read_bytes())
    (ROOT / "amendlens_colab_export_full_v0.2.0.json").write_bytes(export.read_bytes())
    print(len(rows), len(families), metrics["multi_group_families"], len(queue["items"]), len(lexical), len(bilingual))
    print(lexical[:5], bilingual[:5], largest[:5])


if __name__ == "__main__":
    main()
