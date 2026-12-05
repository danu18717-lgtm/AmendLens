"""Normalize bilingual seed and pilot records without writing into their source files."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

if __package__:
    from .dataset_validation import category_for, seed_examples, validate
else:
    from dataset_validation import category_for, seed_examples, validate

HERE = Path(__file__).resolve().parent
DEFAULT_TAXONOMY = HERE.parents[1] / "legal_domains.json"
LANGUAGE_ALIASES = {"en": "en", "english": "en", "en-in": "en",
                    "kn": "kn", "kannada": "kn", "kn-in": "kn"}
STATUS_ALIASES = {"in_scope": "in_scope", "out_of_scope": "out_of_scope",
                  "clarification_required": "clarification_required"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_records(path):
    if path.suffix.lower() == ".jsonl":
        records = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    else:
        records = read_json(path)
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        raise ValueError(f"Expected flat record objects in {path}")
    return records


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def identifier(value):
    if type(value) not in (str, int) or not str(value).strip():
        raise ValueError("Group and family IDs must be nonempty strings or integers")
    source = str(value).strip()
    portable = re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-")
    if not portable:
        raise ValueError(f"Group or family ID is not portable: {source!r}")
    if portable != source:
        portable += "-" + hashlib.sha256(source.encode()).hexdigest()[:8]
    return portable


def label_map(taxonomy):
    by_key = {item["key"]: item["id"] for item in taxonomy["domains"]}
    if taxonomy["version"] != "0.2.0" or list(by_key.values()) != list(range(14)):
        raise ValueError("Expected the ordered 14-label taxonomy v0.2.0")
    return by_key | {alias: by_key[key] for alias, key in taxonomy["compatibility"]["key_aliases"].items()}


def normalize_labels(values, mapping):
    if values is None:
        return None
    if not isinstance(values, list):
        raise ValueError("Labels must be an array of IDs/keys or null")
    normalized = []
    for value in values:
        if type(value) is int and 0 <= value < 14:
            normalized.append(value)
        elif isinstance(value, str) and value in mapping:
            normalized.append(mapping[value])
        else:
            raise ValueError(f"Unknown label {value!r}")
    if len(normalized) != len(set(normalized)):
        raise ValueError("Duplicate canonical label ID")
    return sorted(normalized)


def seed_rows(taxonomy):
    for example in seed_examples(taxonomy):
        for language, text in example["scenario"].items():
            yield {
                "group_id": example["id"], "text": text, "language": language,
                "labels": example["expected_label_ids"], "status": example["status"],
                "label_vector": example["label_vector"], "supervision_mask": example["supervision_mask"],
                "rationale": example.get("rationale", "Original illustrative taxonomy seed"),
                "clarification_question": example.get("clarification_question", {}).get(language),
            }


def normalize_row(row, taxonomy, source, families):
    mapping = label_map(taxonomy)
    language = LANGUAGE_ALIASES.get(str(row.get("language", row.get("lang", ""))).strip().lower())
    if not language:
        raise ValueError("Expected English or Kannada language metadata")
    gid = identifier(row.get("group_id", row.get("scenario_group_id")))
    if source == "seed" and not gid.startswith("seed-"):
        gid = "seed-" + gid
    family = families.get(gid, row.get("scenario_family_id") or f"family-{gid}")
    if row.get("taxonomy_version", taxonomy["version"]) != taxonomy["version"]:
        raise ValueError(f"{gid} uses a different taxonomy version")
    labels = normalize_labels(row.get("labels", row.get("label_ids", row.get("expected_label_ids"))), mapping)
    status = row.get("status")
    for flag in ("out_of_scope", "clarification_required"):
        if flag in row and type(row[flag]) is not bool:
            raise ValueError(f"{gid} has a non-boolean {flag} flag")
    if not status:
        category_hint = str(row.get("category", "")).strip().lower().replace("-", "_")
        if row.get("clarification_required") or category_hint == "clarification_required":
            status = "clarification_required"
        elif row.get("out_of_scope") or category_hint == "out_of_scope":
            status = "out_of_scope"
        else:
            status = "in_scope"
    status = STATUS_ALIASES.get(str(status).strip().lower().replace("-", "_"))
    if not status:
        raise ValueError(f"{gid} has an unsupported status")
    for flag in ("out_of_scope", "clarification_required"):
        if flag in row and row[flag] != (status == flag):
            raise ValueError(f"{gid} has inconsistent {flag} metadata")

    if status == "clarification_required":
        if row.get("label_vector") is not None or row.get("supervision_mask") is not None:
            raise ValueError(f"{gid} has a supervised target on a clarification record")
        labels = vector = mask = None
    else:
        if labels is None and status == "out_of_scope":
            labels = []
        if labels is None or bool(labels) != (status == "in_scope"):
            raise ValueError(f"{gid} has missing or inconsistent labels")
        expected = [int(i in labels) for i in range(14)]
        vector = row.get("label_vector", expected)
        mask = row.get("supervision_mask", [1] * 14)
    return {
        "scenario_id": f"{gid}-{language}", "group_id": gid, "scenario_family_id": identifier(family),
        "text": row.get("text", row.get("scenario_text")), "language": language, "labels": labels,
        "label_vector": vector, "supervision_mask": mask, "category": category_for(labels, status),
        "status": status, "clarification_required": status == "clarification_required",
        "out_of_scope": status == "out_of_scope", "rationale": row.get("rationale") or "Pending annotation review",
        "clarification_question": row.get("clarification_question"), "source": row.get("source") or source,
        "taxonomy_version": taxonomy["version"], "review_status": row.get("review_status") or "pending",
    }


def split_by_family(rows, *, seed="amendlens-v0.2.0"):
    """Assign a whole family deterministically. Review achieved class balance before training."""
    partitions = defaultdict(list)
    for row in rows:
        digest = hashlib.sha256(f"{seed}:{row['scenario_family_id']}".encode()).digest()
        bucket = int.from_bytes(digest[:8], "big") % 100
        name = "train" if bucket < 80 else "validation" if bucket < 90 else "test"
        partitions[name].append(row)
    return dict(partitions)


def validate_family_splits(partitions):
    assigned = {}
    groups = {}
    for split, rows in partitions.items():
        for row in rows:
            family = row["scenario_family_id"]
            group = row["group_id"]
            if groups.setdefault(group, family) != family:
                raise ValueError(f"Scenario group has inconsistent family IDs: {group}")
            if assigned.setdefault(family, split) != split:
                raise ValueError(f"Scenario family crosses splits: {family}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="*")
    parser.add_argument("--source", choices=["seed", "pilot", "colab"], default="colab")
    parser.add_argument("--include-taxonomy-seeds", action="store_true")
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--crosswalk", type=Path, default=HERE / "scenario_family_crosswalk.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-records", type=int, help="reject an incomplete export for a planned checkpoint")
    args = parser.parse_args()
    if args.output.resolve() in {path.resolve() for path in (args.taxonomy, args.crosswalk, *args.inputs)}:
        parser.error("Output must differ from taxonomy, crosswalk, and input paths")
    taxonomy = read_json(args.taxonomy)
    families = read_json(args.crosswalk)["group_to_family"]
    rows = []
    if args.include_taxonomy_seeds:
        rows.extend(normalize_row(row, taxonomy, "seed", families) for row in seed_rows(taxonomy))
    for path in args.inputs:
        try:
            rows.extend(normalize_row(row, taxonomy, args.source, families) for row in read_records(path))
        except (OSError, ValueError) as error:
            parser.error(f"{path}: {error}")
    if not rows:
        parser.error("Supply an input dataset or --include-taxonomy-seeds")
    if args.expected_records is not None and len(rows) != args.expected_records:
        parser.error(f"Expected {args.expected_records} records, found {len(rows)}")
    report = validate(rows, taxonomy, family_crosswalk=families)
    if report["quality_checks"]["errors"]:
        parser.error("\n".join(report["quality_checks"]["errors"]))
    write_json(args.output, rows)
    print(f"Exported {len(rows)} rows across {len({row['scenario_family_id'] for row in rows})} scenario families")


if __name__ == "__main__":
    main()
