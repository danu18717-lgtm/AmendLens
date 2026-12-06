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
