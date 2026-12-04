import json
from collections import Counter
from contextlib import closing

from .database import DATA, connect, default_database


def evaluate(db, cases):
    total = Counter()
    outcomes = []
    for case in cases:
        rows = db.execute("""SELECT a.category,n.candidates FROM constitution_notes n
            JOIN review_assessments a ON a.note_id=n.id WHERE n.page=? AND n.marker=?""",
            (case["page"], case["marker"])).fetchall()
        predicted = set()
        if len(rows) == 1 and rows[0][0] == "high_confidence_automated":
            predicted = set(json.loads(rows[0][1]))
        expected = set(case["targets"])
        total.update({"true_positive": len(predicted & expected), "false_positive": len(predicted - expected),
                      "false_negative": len(expected - predicted), "predicted_notes": bool(predicted),
                      "positive_notes": bool(expected)})
        outcomes.append(case | {"predicted": sorted(predicted), "exact": predicted == expected})
    tp, fp, fn = (total[key] for key in ("true_positive", "false_positive", "false_negative"))
    return dict(total) | {
        "sample_notes": len(cases), "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "coverage": total["predicted_notes"] / len(cases) if cases else None,
        "independent_validation": False, "cases": outcomes,
    }


if __name__ == "__main__":
    cases = json.loads((DATA / "evaluation" / "phase31-reference.json").read_text(encoding="utf-8"))
    with closing(connect(default_database())) as db:
        print(json.dumps(evaluate(db, cases), indent=2))
