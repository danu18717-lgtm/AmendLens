from copy import deepcopy
from pathlib import Path

import pytest

from data.training.dataset_importer import normalize_row, read_json, read_records, split_by_family, validate_family_splits
from data.training.dataset_validation import validate

TRAINING = Path(__file__).resolve().parents[2] / "data" / "training"
TAXONOMY = read_json(TRAINING.parents[1] / "legal_domains.json")
FAMILIES = read_json(TRAINING / "scenario_family_crosswalk.json")["group_to_family"]


def test_review_export_and_family_integrity():
    rows = read_json(TRAINING / "amendlens_colab_export_v0.2.0.json")
    quality = validate(rows, TAXONOMY, family_crosswalk=FAMILIES)["quality_checks"]
    assert not quality["errors"]
    assert len(rows) == 358
    assert set(FAMILIES) == {row["group_id"] for row in rows}
    assert FAMILIES["pilot-035"] == FAMILIES["pilot-036"] == FAMILIES["seed-domain-8-4"]
    partitions = split_by_family(rows)
    assert partitions == split_by_family(rows)
    validate_family_splits(partitions)
    group = [row for row in rows if row["group_id"] in ("pilot-035", "pilot-036")]
    with pytest.raises(ValueError, match="crosses splits"):
        validate_family_splits({"train": group[:2], "test": group[2:]})


def test_import_canonical_and_legacy_keys_with_partial_mask(tmp_path):
    source = tmp_path / "test.jsonl"
    source.write_text(
        '{"scenario_group_id":"legacy-1","lang":"English","scenario_text":"Mixed issue",'
        '"labels":["banking_finance","government_administrative",7],"supervision_mask":'
        '[0,1,1,1,1,1,1,1,1,1,1,1,1,1]}\n', encoding="utf-8",
    )
    row = normalize_row(read_records(source)[0], TAXONOMY, "colab", {})
    assert row["scenario_id"] == "legacy-1-en"
    assert row["labels"] == [7, 10, 12]
    assert row["label_vector"][0] == row["supervision_mask"][0] == 0
    assert row["label_vector"][10] == row["supervision_mask"][10] == 1
    kn = row | {"scenario_id": "legacy-1-kn", "language": "kn", "text": "ಸಂಯುಕ್ತ ಸಮಸ್ಯೆ"}
    assert not validate([row, kn], TAXONOMY)["quality_checks"]["errors"]
    raw = read_records(source)[0]
    raw["labels"] = ["banking_finance", "banking_financial"]
    with pytest.raises(ValueError, match="Duplicate canonical"):
        normalize_row(raw, TAXONOMY, "colab", {})


def test_clarification_and_unrestricted_label_shape():
    base = {"group_id": "test", "text": "Facts missing", "language": "en",
            "category": "clarification-required", "labels": [10],
            "clarification_question": "Which kind of transaction?"}
    row = normalize_row(base, TAXONOMY, "colab", {})
    assert row["clarification_required"] and not row["out_of_scope"]
    assert row["labels"] is row["label_vector"] is row["supervision_mask"] is None
    with pytest.raises(ValueError, match="supervised target"):
        normalize_row(base | {"label_vector": [0] * 14}, TAXONOMY, "colab", {})
    seed = read_json(TRAINING / "amendlens_colab_export_v0.2.0.json")[0:2]
    broad = [
        normalize_row(row | {"labels": list(range(14)), "label_vector": [1] * 14}, TAXONOMY, "colab", FAMILIES)
        for row in seed
    ]
    assert broad[0]["category"] == "five-plus-domain"
    assert not validate(broad, TAXONOMY)["quality_checks"]["errors"]
    ambiguous = deepcopy(broad)
    for item in ambiguous:
        item["supervision_mask"][0] = 0
    assert any("unsupervised positive" in message for message in validate(ambiguous, TAXONOMY)["quality_checks"]["errors"])
