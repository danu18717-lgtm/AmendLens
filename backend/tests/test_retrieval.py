from dataclasses import replace
from types import SimpleNamespace

import pytest

from backend.app.domain_inference import DomainScore
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import Corpus, Evidence
from backend.app.retrieval_lexical import prepare, tokens


def article():
    return Evidence("constitution:1:21A", "constitution-en", 1, "The Constitution of India", "21A",
                    "article", "Right to education.", "Part III", "Right to education", 42, 42,
                    "https://example.gov.in/source.pdf", "en", "India", None, "indexed_edition",
                    "indexed_verified_edition", "a" * 64, (0,))


def test_unicode_terms_and_number_identifiers():
    assert tokens("ಶಿಕ್ಷಣದ ಹಕ್ಕು") == ["ಶಿಕ್ಷಣದ", "ಹಕ್ಕು"]
    _, articles, amendments, sections, expansions = prepare("ಅನುಚ್ಛೇದ ೨೧A 86th Amendment Section 23")
    assert prepare("Article 19(1)(a)")[1] == {"19(1)(a)"}
    assert (articles, amendments, sections, expansions) == ({"21a"}, {86}, {"23"}, [])


def test_lookup_and_safeguards():
    base = article()
    note = replace(base, id="note:86", kind="reviewed_amendment_note", amendment=86,
                   excerpt="Source note", verification="reviewed_mapping", lifecycle="historical_change")
    index = Retrieval(Corpus((base, note), "example", (), ()))
    classifier = SimpleNamespace(predict=lambda *_: SimpleNamespace(labels=(DomainScore(13, .3668),)))
    direct = index.search("Which amendment introduced Article 21A?", "en", 3, classifier,
                          mode="hybrid_guided")
    assert direct["evidence"][0]["id"] == note.id
    assert direct["evidence"][0]["excerpt"] == "Source note"
    assert index.search("ಶಿಕ್ಷಣದ ಹಕ್ಕು", "kn", 3)["evidence"][0]["language"] == "en"
    assert index.search("My friend got beaten by an unknown guy.", "en", 3)["status"] == "insufficient_verified_evidence"
    vague = index.search("I have a serious problem. What should I do?", "en", 3, classifier,
                         mode="hybrid_guided")
    assert vague["status"] == "clarification_required" and not vague["classifier_predictions"]
    assert index.search("ಆಕಾಶದ ಬಣ್ಣ ಏನು?", "kn", 3)["status"] == "no_relevant_evidence"
    assert index.search("Article 21A", "en", 3, mode="semantic")["status"] == "retrieval_unavailable"


def test_fusion_does_not_filter_other_domains():
    base = article()
    semantic = SimpleNamespace(version="fixture", rank=lambda *_: [(0, 0.8)])
    index = Retrieval(Corpus((base,), "example", (), ()), semantic)
    classifier = SimpleNamespace(predict=lambda *_: SimpleNamespace(labels=(DomainScore(1, .96),)))
    result = index.search("Article 21A", "en", 1, classifier, mode="hybrid_guided")
    assert result["evidence"][0]["domain_boost"] == 0
    assert result["evidence"][0]["semantic_rank"] == 1
    assert result["evidence"][0]["bm25_rank"] == 1


def test_vector_payload_integrity(tmp_path):
    np = pytest.importorskip("numpy")
    from backend.app.retrieval_vectors import build_index, descriptor, load_matrix

    corpus = Corpus((article(),), "example", (), ())
    def encode(texts):
        matrix = np.zeros((len(texts), 1024), dtype=np.float32)
        matrix[:, 0] = 1.0
        return matrix
    encoder = SimpleNamespace(fingerprint="fixture", encode=encode)
    assert build_index(corpus, encoder, tmp_path) == 4096
    expected = descriptor(corpus, encoder)
    assert load_matrix(tmp_path, expected)[0, 0] == 1
    with pytest.raises(ValueError, match="stale"):
        load_matrix(tmp_path, {**expected, "corpus": "different"})
    payload = tmp_path / "vectors.f32"
    payload.write_bytes(b"\x01" + payload.read_bytes()[1:])
    with pytest.raises(ValueError, match="integrity"):
        load_matrix(tmp_path, expected)
def test_real_faiss_exact_index_with_fixture(tmp_path):
    np = pytest.importorskip("numpy")
    pytest.importorskip("faiss")
    from backend.app.retrieval_vectors import DenseIndex, build_index

    first = article()
    second = replace(first, id="constitution:1:22", provision="22", heading="Detention")
    corpus = Corpus((first, second), "example", (), ())
    def encode(texts):
        matrix = np.zeros((len(texts), 1024), dtype=np.float32)
        for index, text in enumerate(texts):
            matrix[index, int("Detention" in text)] = 1
        return matrix
    encoder = SimpleNamespace(version="fixture", fingerprint="fixture", encode=encode)
    build_index(corpus, encoder, tmp_path)
    assert DenseIndex(corpus, encoder, tmp_path).rank("Detention", 2) == [(1, 1.0), (0, 0.0)]

def test_corpus_omits_ineligible_units_and_detects_changed_source(tmp_path):
    import sqlite3
    from hashlib import sha256
    from backend.app.database import initialize
    from backend.app.retrieval_corpus import load_corpus

    db_path = tmp_path / "knowledge.sqlite3"
    archive = tmp_path / "constitution.pdf"
    archive.write_bytes(b"fixture archive")
    digest = sha256(archive.read_bytes()).hexdigest()
    initialize(db_path)
    with sqlite3.connect(db_path) as db:
        db.execute("INSERT INTO official_sources VALUES (?,?,?,?,?)",
                   ("publisher", "Publisher", "https://example.gov.in/", "verified", "2020-01-01"))
        db.execute("""
            INSERT INTO source_versions
            (id, document_key, title, publisher, official_url, version, retrieved_at, sha256, jurisdiction, verification)
            VALUES (1,'constitution-en','Constitution','Publisher','https://example.gov.in/a.pdf',
                    'edition','2020-01-01',?,'India','verified')
        """, (digest,))
        db.execute("""
            INSERT INTO ingested_documents
            (source_version_id, source_id, category, sha256, raw_file, languages_json, verified_on,
             page_count, review_page_count, pdf_metadata_json, extractor_version)
            VALUES (1,'publisher','constitution',?,'constitution.pdf','["en"]','2020-01-01',1,0,'{}','fixture')
        """, (digest,))
        db.execute("INSERT INTO constitution_index VALUES(1,'test','{}')")
        for reference, parent, kind, omitted in (
            ("21", None, "article", 0), ("22", None, "article", 1), ("22(1)", "22", "clause", 0)
        ):
            db.execute("INSERT INTO constitution_units VALUES(1,?,?,?,'heading','wording','wording',1,1,NULL,?)",
                       (reference, parent, kind, omitted))
        for note_id, state in ((1, "reviewed"), (2, "candidate")):
            db.execute("INSERT INTO constitution_notes VALUES(?,1,1,1,NULL,?,'1','wording','[]',?)",
                       (note_id, note_id, state))
            db.execute("""
                INSERT INTO constitution_changes
                (note_id,amendment_number,act_name,amendment_year,target,status)
                VALUES (?,86,'Fixture amendment',2002,'21',?)
            """, (note_id, "verified" if note_id == 1 else "extracted"))

    corpus = load_corpus(db_path, tmp_path)
    assert [(item.kind, item.provision) for item in corpus.evidence] == [
        ("reviewed_amendment_note", "21"), ("article", "21")
    ]
    archive.write_bytes(b"modified")
    with pytest.raises(ValueError, match="hash mismatch"):
        load_corpus(db_path, tmp_path)
