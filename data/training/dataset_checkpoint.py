"""Append a reviewed bilingual candidate batch and write an unsplit working checkpoint."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

from dataset_importer import normalize_row, read_json, write_json
from dataset_validation import validate

ROOT = Path(__file__).resolve().parent
TARGET = 2000


def write_records(path, records):
    path.write_text("[\n" + ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in records)
                    + "\n]\n", encoding="utf-8")


def checkpoint(previous, batch, metadata, number, base_commit):
    if re.fullmatch(r"[0-9]{2,}", number) is None:
        raise ValueError("Checkpoint number must use at least two digits")
    crosswalk_path = ROOT / "scenario_family_crosswalk.json"
    queue_path = ROOT / "DATASET_ANNOTATION_REVIEW_QUEUE.json"
    taxonomy_path = ROOT.parents[1] / "legal_domains.json"
    taxonomy = read_json(taxonomy_path)
    crosswalk = read_json(crosswalk_path)
    families = crosswalk["group_to_family"]
    queue = read_json(queue_path)
    previous_rows = read_json(previous)
    previous_groups = {row["group_id"] for row in previous_rows}
    batch_groups = {row["group_id"] for row in batch}
    if not batch_groups or previous_groups & batch_groups or not set(metadata["families"]) <= batch_groups:
        raise ValueError("New batch needs unused group IDs and batch-local family overrides")
    if len(previous_rows) + len(batch) > TARGET:
        raise ValueError("Batch exceeds the approved total")
    for group in batch_groups:
        families[group] = metadata["families"].get(group, f"family-{group}")
    rows = [normalize_row(row, taxonomy, f"synthetic_batch{number}", families) for row in batch]
    combined = previous_rows + rows
    report = validate(combined, taxonomy, family_crosswalk=families)
    quality = report["quality_checks"]
    if quality["errors"]:
        raise ValueError("\n".join(quality["errors"]))
    for flag in quality["near_duplicates"]:
        left, right = flag["records"]
        group_ids = {item.rsplit("-", 1)[0] for item in (left, right)}
        if group_ids & batch_groups:
            metadata["issues"].append({"type": "lexical_near_duplicate", "group_ids": sorted(group_ids),
                                       "reason": f"Lexical score {flag['score']}. Review wording and family together."})
    for item in metadata["issues"]:
        if not set(item["group_ids"]) <= previous_groups | batch_groups:
            raise ValueError(f"Unknown group in review queue: {item['group_ids']}")
    queue["items"].extend(dict(item, status="pending") for item in metadata["issues"])
    queue["checkpoint"] = number
    grouped = defaultdict(list)
    for group, family in sorted(families.items()):
        grouped[family].append(group)
    crosswalk["group_to_family"] = dict(sorted(families.items()))
    crosswalk["multi_group_families"] = {family: groups for family, groups in sorted(grouped.items()) if len(groups) > 1}
    report["checkpoint"] = {"number": number, "added_records": len(rows), "families": len(grouped)}
    name = f"checkpoint{number}"
    paths = {
        "batch": ROOT / f"amendlens_dataset_batch{number}_v0.2.0.json",
        "combined": ROOT / f"amendlens_dataset_{name}_v0.2.0.json",
        "colab": ROOT / f"amendlens_colab_export_{name}_v0.2.0.json",
        "distribution": ROOT / f"dataset_distribution_{name}.json",
        "manifest": ROOT / f"dataset_manifest_{name}.json",
    }
    if any(path.exists() for path in paths.values()):
        raise ValueError(f"{name} already exists")
    write_records(paths["batch"], rows)
    write_records(paths["combined"], combined)
    write_records(paths["colab"], combined)
    write_json(paths["distribution"], report)
    write_json(crosswalk_path, crosswalk)
    write_json(queue_path, queue)
    repo = ROOT.parents[1]
    artifacts = [value for key, value in paths.items() if key != "manifest"]
    artifacts += [previous.resolve(), crosswalk_path, queue_path, taxonomy_path]
    write_json(paths["manifest"], {
        "taxonomy_version": taxonomy["version"], "status": "pending_review",
        "base_commit": base_commit, "base_records": len(previous_rows), "new_records": len(rows),
        "checkpoint_records": len(combined), "target_records": TARGET, "remaining_records": TARGET - len(combined),
        "bilingual_groups": len(previous_groups | batch_groups), "families": len(grouped), "split": None,
        "provenance": {"previous": previous.name, "new": f"synthetic_batch{number}"},
        "sha256": {path.relative_to(repo).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in sorted(set(artifacts))},
    })
    return len(combined), quality


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("batch", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--number", required=True)
    parser.add_argument("--base-commit", required=True)
    args = parser.parse_args()
    total, quality = checkpoint(args.previous, read_json(args.batch), read_json(args.metadata),
                                args.number, args.base_commit)
    print(f"{total} records; {TARGET-total} remaining; {len(quality['near_duplicates'])} lexical flags")


if __name__ == "__main__":
    main()
