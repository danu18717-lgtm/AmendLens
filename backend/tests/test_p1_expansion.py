import json

import pytest

from backend.app.database import ROOT, connect
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus


def test_all_14_domains_represented_and_corpus_intact():
    db_path = ROOT / "backend" / "data" / "amendlens.sqlite3"
    rt_path = ROOT / "runtime" / "amendlens.sqlite3"
    corpus = load_corpus(db_path, ROOT / "data")
    rt_corpus = load_corpus(rt_path, ROOT / "data")
    assert corpus.fingerprint == rt_corpus.fingerprint
    assert not corpus.exclusions
    assert len(corpus.evidence) >= 2565

    # All 14 domains (0..13) have verified evidence chunks in the corpus
    present_domains = {d for row in corpus.evidence for d in row.domain_ids}
    assert present_domains == set(range(14))

    with connect(db_path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        prov_count = db.execute("SELECT count(*) FROM legal_provisions WHERE verified_on IS NOT NULL").fetchone()[0]
        assert prov_count == 187


@pytest.mark.parametrize("query,expected_doc,expected_prov", (
    ("My neighbour blocked the shared access path to my house.", "specific-relief-act-1963", "Section 38"),
    ("My manager fired me after I applied for maternity leave.", "code-on-social-security-2020", "Section 68"),
    ("What can I do about sexual harassment at my workplace?", "posh-act-2013", "Section 4"),
    ("My husband hits me and threatens to throw me out of the house.", "protection-of-women-from-domestic-violence-act-2005", "Section 19"),
    ("In-laws are demanding dowry after marriage.", "dowry-prohibition-act-1961", "Section 4"),
    ("Someone is forcing a 16-year-old girl into child marriage.", "prohibition-of-child-marriage-act-2006", "Section 13"),
    ("Can a married daughter claim equal share in ancestral property?", "hindu-succession-act-1956", "Section 6"),
    ("My mutation record in Karnataka Pahani RTC is wrong.", "karnataka-land-revenue-act-1964", "Section 129"),
    ("Someone created a fake Instagram profile with my name and photos.", "information-technology-act-2000", "Section 66C"),
    ("A private school refused RTE admission for my child.", "right-to-education-act-2009", "Section 12"),
    ("Seniors are ragging first-year students in college hostel.", "ugc-anti-ragging-regulations-2009", "Regulation 7"),
    ("A factory is dumping chemical waste into our stream.", "water-act-1974", "Section 24"),
    ("An unknown loan appears on my CIBIL credit report.", "credit-information-companies-act-2005", "Section 21"),
    ("Where can I file a motor accident compensation MACT claim?", "motor-vehicles-act-1988", "Section 166"),
    ("My RTI application has had no reply for 40 days.", "right-to-information-act-2005", "Section 7"),
    ("How do I get free legal aid and settle through Lok Adalat?", "legal-services-authorities-act-1987", "Section 19"),
))
def test_p1_cross_domain_verified_statutory_retrieval(query, expected_doc, expected_prov):
    corpus = load_corpus(ROOT / "backend" / "data" / "amendlens.sqlite3", ROOT / "data")
    retrieval = Retrieval(corpus)
    res = retrieval.search(query, "en", 5)
    assert res["status"] == "verified_evidence"
    assert any(
        ev["document"] == expected_doc
        and ev["provision"] == expected_prov
        and ev["verification"] == "verified_provision"
        and ev["lifecycle"] == "current"
        and ev["effective_date"]
        and ev["url"].startswith("https://")
        for ev in res["evidence"]
    )


def test_dataset_v23_grounding_integrity():
    v23_dir = ROOT / "AmendLens_Dataset_v2.3"
    stats = json.loads((v23_dir / "dataset_statistics.json").read_text(encoding="utf-8"))
    assert stats["dataset_version"] == "2.3"
    assert stats["query_records"] == 700
    assert stats["independently_legally_reviewed"] == 0
    assert stats["legal_evidence_statuses"]["evidence_mapped_pending_legal_review"] >= 200
    records = [json.loads(line) for line in (v23_dir / "development.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(records) == 700
    assert all("grounding" in r and r["grounding"]["independently_legally_reviewed"] is False for r in records)
