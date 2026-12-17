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


@pytest.mark.parametrize(("question", "language", "expected"), [
    ("How do I appeal the decision?", "en", "when and where"),
    ("Legal notice", "en", "Who issued"),
    ("I need advice about a delayed refund. What facts do you need from me?", "en", "What happened"),
    ("ಯಾವ ಮಾಹಿತಿ ಬೇಕು?", "kn", "ಏನಾಯಿತು"),
])
def test_material_clarification_without_retrieval(question, language, expected):
    result = Retrieval(Corpus((article(),), "example", (), ())).search(question, language, 3)
    assert result["status"] == "clarification_required"
    assert expected in result["clarification_question"]
    assert not result["evidence"] and not result["dense_rankings_used"]


def test_clear_legal_question_with_procedural_cue_still_retrieves():
    result = Retrieval(Corpus((article(),), "example", (), ())).search(
        "Can I rely on Article 21A to appeal my child's exclusion from school?", "en", 3,
    )
    assert result["status"] == "verified_evidence"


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


def test_incremental_index_reuses_unchanged_vectors_after_reordering(tmp_path):
    np = pytest.importorskip("numpy")
    from backend.app.retrieval_corpus import evidence_fingerprint
    from backend.app.retrieval_vectors import build_index, descriptor, load_matrix

    first = article()
    second = replace(first, id="second", excerpt="Original evidence")
    rows = (first, second)
    corpus = Corpus(rows, evidence_fingerprint(rows), (), ())
    encoded = []

    def encode(texts):
        encoded.extend(texts)
        matrix = np.zeros((len(texts), 1024), dtype=np.float32)
        matrix[:, len(encoded)] = 1
        return matrix

    encoder = SimpleNamespace(fingerprint="fixture", encode=encode)
    build_index(corpus, encoder, tmp_path)
    old = load_matrix(tmp_path, descriptor(corpus, encoder))
    new = replace(first, id="new", excerpt="New evidence")
    changed = replace(second, excerpt="Changed evidence")
    rows = (changed, new, first)
    updated = Corpus(rows, evidence_fingerprint(rows), (), ())
    encoded.clear()
    build_index(updated, encoder, tmp_path)
    assert {text.splitlines()[-1] for text in encoded} == {"Changed evidence", "New evidence"}
    assert load_matrix(tmp_path, descriptor(updated, encoder))[2].tobytes() == old[0].tobytes()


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
        db.execute("INSERT INTO constitution_notes VALUES(3,1,1,1,NULL,3,'3','fixture change','[]','reviewed')")
        db.execute("""
            INSERT INTO constitution_changes
            (note_id,amendment_number,act_name,amendment_year,target,operation,status)
            VALUES (3,44,'Fixture amendment, 1978',1978,'22','omission','verified')
        """)

    corpus = load_corpus(db_path, tmp_path)
    assert [(item.kind, item.provision) for item in corpus.evidence] == [
        ("reviewed_amendment_note", "21"), ("article", "21")
    ]
    assert "amendment-note:1:1:2:86:21" not in corpus.relationships
    historical = corpus.relationships["amendment-note:1:1:3:44:22"]
    assert historical.historical_only and historical.operation == "omission"
    assert corpus.evidence_by_id[historical.source.id] == historical.source
    archive.write_bytes(b"modified")
    with pytest.raises(ValueError, match="hash mismatch"):
        load_corpus(db_path, tmp_path)


def test_inflected_kannada_uses_heading_and_reviewed_link_without_fixed_ids():
    education = replace(article(), id="education", provision="901")
    house = replace(article(), id="house", provision="902",
                    heading="Reservation of seats for women in the House of the People")
    assembly = replace(house, id="assembly", provision="903",
                       heading="Reservation of seats for women in the Legislative Assemblies of the States")
    notes = tuple(replace(item, id=f"note-{item.id}", kind="reviewed_amendment_note",
                          excerpt=f"Original {item.id} footnote.", amendment=199,
                          lifecycle="historical_change", verification="reviewed_mapping")
                  for item in (education, house, assembly))
    index = Retrieval(Corpus((education, house, assembly, *notes), "fixture", (), ()))
    for text, expected in (
        ("ಶಿಕ್ಷಣದ ಹಕ್ಕನ್ನು ಯಾವ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿಯ ಮೂಲಕ ಸೇರಿಸಲಾಯಿತು?", "note-education"),
        ("ಲೋಕಸಭೆಯಲ್ಲಿ ಮಹಿಳೆಯರಿಗೆ ಮೀಸಲಾತಿಯನ್ನು ಯಾವ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿಯ ಮೂಲಕ ತರಲಾಯಿತು?", "note-house"),
    ):
        result = index.search(text, "kn", 5, mode="bm25", debug=True)
        assert result["original_query"] == text
        assert result["query_processing"]["semantic_reformulation"]
        assert result["evidence"][0]["id"] == expected
        assert all(item["id"] != "note-assembly" for item in result["evidence"])
        assert result["evidence"][0]["excerpt"] == next(item.excerpt for item in notes if item.id == expected)


def test_statutory_gap_blocks_incidental_constitutional_topic():
    index = Retrieval(Corpus((article(),), "fixture", (), ()))
    partial = index.search("Show Article 21A. My salary was withheld.", "en", 5)
    assert partial["status"] == "partial_verified_evidence"
    result = index.search("I teach the right to education. My employer did not pay me.", "en", 5)
    assert result["status"] == "insufficient_verified_evidence"
    assert not result["evidence"]
    assert "employment statutory text" in result["coverage_limitations"][0]


def test_dense_similarity_alone_does_not_certify_evidence():
    dense = SimpleNamespace(version="fixture", rank=lambda *_: [(0, .99)])
    index = Retrieval(Corpus((article(),), "fixture", (), ()), dense)
    result = index.search("Could I repair my bicycle?", "en", 5, debug=True)
    assert not result["evidence"]
    assert result["diagnostics"]["rejected"][0]["reason"] == "insufficient_relevance_for_authoritative_selection"


def test_ebt_evidence_gap_preserves_language_and_handles_kanglish():
    from backend.app.database import default_database
    from backend.app.retrieval import EBT_EVIDENCE_GAP, Retrieval
    from backend.app.retrieval_api import DATA
    from backend.app.retrieval_corpus import load_corpus

    rt = Retrieval(load_corpus(default_database(), DATA))
    for lang, expected_lang in (("en", "en"), ("kn", "kn"), ("kn-Latn", "en")):
        res = rt.search("Unauthorized UPI transaction zero liability", lang, 5)
        assert res["language"] == lang
        assert EBT_EVIDENCE_GAP[expected_lang] in res["coverage_limitations"]


def test_constitutional_61st_amendment_and_land_acquisition_anchors():
    from backend.app.database import default_database
    from backend.app.retrieval import Retrieval
    from backend.app.retrieval_api import DATA
    from backend.app.retrieval_corpus import load_corpus

    rt = Retrieval(load_corpus(default_database(), DATA))
    res_61 = rt.search("Which constitutional amendment reduced the voting age from 21 to 18?", "en", 5)
    assert res_61["status"] == "verified_evidence"
    assert any(e["provision"] == "326" for e in res_61["evidence"])

    res_land = rt.search("What about government acquisition of agricultural land?", "en", 5)
    assert res_land["status"] == "verified_evidence"
    assert any(e["provision"] == "300A" for e in res_land["evidence"])


def test_multi_turn_accused_hit_and_run_and_employer_role_correction():
    from backend.app.conversation import analyze_conversation

    hist_a = []
    for turn in (
        "I beat a person yesterday.",
        "He suffered a fracture.",
        "He filed a police complaint against me.",
        "Today is my court hearing.",
        "I don't have money to hire a lawyer.",
    ):
        st = analyze_conversation(turn, "en", hist_a)
        assert st.user_role == "accused_or_defence"
        hist_a.append({"role": "user", "content": turn})

    hist_b = []
    for turn in (
        "I met with a bike accident yesterday.",
        "The other person was responsible.",
        "He escaped from the accident spot.",
    ):
        st = analyze_conversation(turn, "en", hist_b)
        hist_b.append({"role": "user", "content": turn})
    assert "road accident" in st.resolved_text.lower() or "accident" in st.resolved_text.lower()

    st_c = analyze_conversation(
        "Actually, I am the employer, not the employee.",
        "en",
        [{"role": "user", "content": "My employer has not paid my salary for three months."}],
    )
    assert st_c.user_role == "employer"
