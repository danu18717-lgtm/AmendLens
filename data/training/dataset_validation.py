"""Validate the AmendLens bilingual pilot and compare it with embedded taxonomy seeds."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import unicodedata

FIELDS = set("""scenario_id group_id scenario_family_id text language labels label_vector
supervision_mask category status clarification_required out_of_scope rationale
clarification_question source taxonomy_version review_status""".split())
CATEGORIES = ("out-of-scope", "single-domain", "two-domain", "three-domain", "four-domain")
LANGUAGES = {"en", "kn"}
THRESHOLD = 0.70
PILOT_TARGET = dict(zip((*CATEGORIES, "clarification-required"), (10, 112, 48, 20, 4, 6)))
FULL_TARGET = dict(zip((*CATEGORIES, "clarification-required"), (100, 1120, 480, 200, 40, 60)))


def normalize(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(c if unicodedata.category(c)[0] in "LMN" else " "
                            for c in normalized).split())


def grams(text):
    return set(text[i:i + 4] for i in range(len(text) - 3))


def seed_examples(taxonomy):
    return [*(example for domain in taxonomy["domains"] for example in domain["positive_examples"]),
            *taxonomy["overlap_examples"], *taxonomy["disposition_examples"]]


def category_for(labels, status):
    if status == "clarification_required":
        return "clarification-required"
    return CATEGORIES[len(labels)] if len(labels) < len(CATEGORIES) else "five-plus-domain"


def distribution(rows, domains):
    classes = Counter(label for row in rows for label in (row["labels"] or []))
    singles = Counter(row["labels"][0] for row in rows if row["category"] == "single-domain")
    return {
        "records": len(rows),
        "bilingual_groups": len({row["group_id"] for row in rows}),
        "records_by_language": dict(sorted(Counter(row["language"] for row in rows).items())),
        "records_by_category": dict(sorted(Counter(row["category"] for row in rows).items())),
        "label_records_by_domain": [
            {"id": item["id"], "key": item["key"], "records": classes[item["id"]],
             "single_domain_groups": singles[item["id"]] // 2}
            for item in domains
        ],
    }


def validate(rows, taxonomy, pilot=False, *, family_crosswalk=None):
    errors = []
    buckets = defaultdict(list)
    seen_ids = set()
    comparable = []
    total_labels = len(taxonomy["domains"])
    if [item["id"] for item in taxonomy["domains"]] != list(range(14)):
        raise ValueError("Taxonomy must define exactly 14 ordered numeric IDs")
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or row.keys() != FIELDS:
            errors.append(f"Record {index} has unexpected or missing fields")
            continue
        sid = row["scenario_id"]
        strings = ("scenario_id", "group_id", "scenario_family_id", "text", "rationale", "source")
        if any(not isinstance(row[k], str) or not row[k].strip() for k in strings):
            errors.append(f"Record {index} has blank or invalid required text")
            continue
        if sid in seen_ids:
            errors.append(f"Repeated scenario_id {sid}")
        seen_ids.add(sid)
        buckets[row["group_id"]].append(row)
        expected_family = (family_crosswalk or {}).get(row["group_id"])
        if expected_family is not None and row["scenario_family_id"] != expected_family:
            errors.append(f"{sid} disagrees with the reviewed family crosswalk")
        language = row["language"]
        status = row["status"]
        labels = row["labels"]
        if language not in ("en", "kn") or status not in ("in_scope", "out_of_scope", "clarification_required"):
            errors.append(f"{sid} has invalid language or status")
            continue
        if not normalize(row["text"]):
            errors.append(f"{sid} has no lexical text")
        contains_kannada_letter = any("\u0c80" <= c <= "\u0cff" and unicodedata.category(c).startswith("L")
                                      for c in row["text"])
        if contains_kannada_letter != (language == "kn"):
            errors.append(f"{sid} has unexpected script")
        if row["taxonomy_version"] != taxonomy["version"] or row["review_status"] != "pending":
            errors.append(f"{sid} has unexpected taxonomy version or review status")
        if row["clarification_required"] is not (status == "clarification_required") or row["out_of_scope"] is not (status == "out_of_scope"):
            errors.append(f"{sid} has inconsistent status flags")
        if status == "clarification_required":
            if not (labels is None and row["label_vector"] is None and row["supervision_mask"] is None
                    and isinstance(row["clarification_question"], str) and row["clarification_question"].strip()):
                errors.append(f"{sid} has invalid clarification metadata")
        else:
            if (not isinstance(labels, list) or len(labels) > total_labels
                    or any(type(label) is not int or not 0 <= label < total_labels for label in labels)
                    or labels != sorted(set(labels))):
                errors.append(f"{sid} has invalid label IDs")
                continue
            if bool(labels) != (status == "in_scope") or row["clarification_question"] is not None:
                errors.append(f"{sid} has inconsistent labels or question")
            expected_vector = [int(label in labels) for label in range(total_labels)]
            vector, mask = row["label_vector"], row["supervision_mask"]
            if (not isinstance(vector, list) or any(type(value) is not int for value in vector)
                    or vector != expected_vector):
                errors.append(f"{sid} has invalid label_vector")
            if (not isinstance(mask, list) or len(mask) != total_labels
                    or any(type(value) is not int or value not in (0, 1) for value in mask)):
                errors.append(f"{sid} has invalid supervision_mask")
            elif any(mask[label] != 1 for label in labels) or (status == "out_of_scope" and 0 in mask):
                errors.append(f"{sid} has unsupervised positive labels or an incomplete out-of-scope mask")
        if row["category"] != category_for(labels, status):
            errors.append(f"{sid} has a category inconsistent with its status and labels")
        comparable.append((sid, language, row["text"], row["group_id"]))

    shared = FIELDS - {"scenario_id", "text", "language", "clarification_question"}
    for gid, pair in buckets.items():
        if len(pair) != 2 or {row["language"] for row in pair if isinstance(row["language"], str)} != LANGUAGES:
            errors.append(f"{gid} must have exactly one English and one Kannada record")
        elif any(pair[0][field] != pair[1][field] for field in shared):
            errors.append(f"{gid} has inconsistent bilingual metadata")

    if pilot and not errors:
        stats = distribution(rows, taxonomy["domains"])
        if stats["records_by_category"] != PILOT_TARGET or stats["records_by_language"] != {"en": 100, "kn": 100}:
            errors.append("Pilot category or language totals differ from the documented pilot plan")
        if any(domain["single_domain_groups"] != 4 for domain in stats["label_records_by_domain"]):
            errors.append("Pilot needs four single-domain groups for every domain")

    seeds = seed_examples(taxonomy)
    comparable.extend((f"seed:{s['id']}:{lang}", lang, text, "")
                      for s in seeds if f"seed-{s['id']}" not in buckets
                      for lang, text in s["scenario"].items())
    indexed = [(sid, lang, gid, cleaned, grams(cleaned))
               for sid, lang, text, gid in comparable if (cleaned := normalize(text))]
    exact, near = [], []
    for a, b in combinations(indexed, 2):
        if a[1] != b[1] or not (a[2] or b[2]):
            continue
        if a[3] == b[3]:
            exact.append([a[0], b[0]])
        elif (total := len(a[4]) + len(b[4])) and (score := 2 * len(a[4] & b[4]) / total) >= THRESHOLD:
            near.append({"records": [a[0], b[0]], "score": round(score, 3)})
    if exact:
        errors.append(f"Detected {len(exact)} exact normalized duplicate pairs")
    seed_rows = [{"group_id": s["id"], "language": lang,
                  "labels": s["expected_label_ids"] if s["status"] != "clarification_required" else None,
                  "category": category_for(s["expected_label_ids"], s["status"])}
                 for s in seeds for lang in s["scenario"]]
    return {
        "taxonomy_version": taxonomy["version"],
        "review_status": "pending",
        "pilot": distribution(rows, taxonomy["domains"]) if not errors else None,
        "seeds": distribution(seed_rows, taxonomy["domains"]),
        "full_target_records_by_category": FULL_TARGET,
        "remaining_after_seed_and_pilot": {
            k: target - sum(isinstance(row, dict) and row.get("category") == k for row in rows)
            - sum(row["category"] == k and f"seed-{row['group_id']}" not in buckets for row in seed_rows) for k, target in FULL_TARGET.items()
        },
        "quality_checks": {"errors": errors, "exact_duplicates": exact, "near_duplicates": near,
                           "near_duplicate_character_4gram_dice_threshold": THRESHOLD},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--taxonomy", type=Path, default=Path(__file__).resolve().parents[2] / "legal_domains.json")
    parser.add_argument("--distribution", type=Path, required=True)
    parser.add_argument("--pilot", action="store_true", help="enforce the planned 100-group pilot balance")
    parser.add_argument("--crosswalk", type=Path, help="validate canonical scenario-family assignments")
    args = parser.parse_args()
    taxonomy = json.loads(args.taxonomy.read_text(encoding="utf-8"))
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        parser.error("A JSON array of records is required")
    families = json.loads(args.crosswalk.read_text(encoding="utf-8"))["group_to_family"] if args.crosswalk else None
    report = validate(data, taxonomy, args.pilot, family_crosswalk=families)
    args.distribution.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    quality = report["quality_checks"]
    print(f"{len(data)} records, {len(quality['errors'])} errors, {len(quality['near_duplicates'])} near-duplicate flags")
    for message in quality["errors"]:
        print(message)
    return int(bool(quality["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
