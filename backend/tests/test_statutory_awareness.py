import pytest
from fastapi.testclient import TestClient

from backend.app.database import DATA, initialize
from backend.app.constitution_index import build_constitution_index
from backend.app.knowledge import seed_knowledge
from backend.app.legal_catalogue import seed_legal_catalogue
from backend.app.main import create_app
from backend.app.statutory_seed import seed_reviewed_statutes


CASES = (
    ("en", "My friend got beaten by an unknown person.", "Magistrate", ("114", "115", "116", "173", "174")),
    ("kn", "ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಯಾರೋ ಹೊಡೆದಿದ್ದಾರೆ.", "ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್", ("114", "115", "116", "173", "174")),
    ("en", "A police officer is demanding money from me.", "seven days", ("7", "8")),
    ("kn", "ಪೊಲೀಸ್ ನನ್ನಿಂದ ಹಣ ಕೇಳುತ್ತಿದ್ದಾರೆ.", "ಏಳು ದಿನ", ("7", "8")),
    ("en", "My employer has not paid my salary.", "government establishments", ("17", "25", "45")),
    ("kn", "ನನ್ನ ಸಂಬಳ ಕೊಟ್ಟಿಲ್ಲ.", "ಸರ್ಕಾರಿ ಸಂಸ್ಥೆ", ("17", "25", "45")),
    ("en", "Someone cheated me online.", "impersonation", ("318", "66D")),
    ("kn", "ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ನನಗೆ ವಂಚನೆ ಮಾಡಿದರು.", "ವಂಚನೆ", ("318", "66D")),
    ("en", "A shopkeeper refuses to refund money for a defective product.", "jurisdiction", ("35", "39")),
    ("kn", "ದೋಷ ಇರುವ ಸರಕಿನ ಹಣವನ್ನು ಅಂಗಡಿ ಮರುಪಾವತಿ ಮಾಡುತ್ತಿಲ್ಲ.", "ದೋಷ ಸಾಬೀತಾದರೆ", ("35", "39")),
)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    database = tmp_path_factory.mktemp("statutes") / "test.sqlite"
    initialize(database)
    seed_knowledge(database)
    build_constitution_index(database)
    seed_legal_catalogue(database)
    seed_reviewed_statutes(database, DATA)
    with TestClient(create_app(database)) as session:
        yield session


@pytest.mark.parametrize("language,question,condition,sections", CASES)
def test_reviewed_statutory_scenario(client, language, question, condition, sections):
    response = client.post("/api/awareness/structured", json={"text": question, "language": language})
    assert response.status_code == 200
    answer = response.json()
    assert answer["status"] in {"verified_excerpt", "verified_lookup", "partial_verified_evidence"}
    assert answer["language"] == language
    assert condition in next(claim["text"] for claim in answer["claims"] if claim["id"] == answer["summary_claim_id"])
    assert {source["provision"] for source in answer["evidence"]} == {"Section " + item for item in sections}
    assert all(source["verification"] == "verified_provision" and source["first_page"] > 0
               and source["url"].startswith("https://") and source["excerpt"] and source["effective_date"]
               for source in answer["evidence"])
    assert len(answer["statutory_provisions"]) == len(sections)


@pytest.mark.parametrize("language,question,condition,sections", (
    ("kn", "ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಅಪರಿಚಿತ ವ್ಯಕ್ತಿಯೊಬ್ಬನಿಂದ ಹೊಡೆತ ಬಿತ್ತು.", "ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್", ("114", "115", "116", "173", "174")),
    ("en", "An unknown person punched my friend.", "Magistrate", ("114", "115", "116", "173", "174")),
))
def test_assault_paraphrases(client, language, question, condition, sections):
    test_reviewed_statutory_scenario(client, language, question, condition, sections)


@pytest.mark.parametrize("language,question", (
    ("en", "Women rights"), ("en", "Mention the women rights"),
    ("en", "What rights do women have in India?"),
    ("kn", "ಮಹಿಳೆಯರ ಹಕ್ಕುಗಳನ್ನು ತಿಳಿಸಿ"),
    ("kn", "ಮಹಿಳೆಯರಿಗೆ ಯಾವ ಹಕ್ಕುಗಳಿವೆ?"),
))
def test_broad_womens_rights(client, language, question):
    answer = client.post("/api/awareness/structured", json={"text": question, "language": language}).json()
    assert {row["provision"] for row in answer["evidence"]} == {"14", "15(1)", "15(3)", "16(2)", "39(d)", "42"}
    assert any(("Directive Principle" if language == "en" else "ನಿರ್ದೇಶಕ ತತ್ವ") in claim["text"]
               for claim in answer["claims"])
    assert not answer["constitutional_amendments"]
    assert any(len(claim["evidence_ids"]) == 3 for claim in answer["claims"])


@pytest.mark.parametrize("language,question,expected", (
    ("kn", "I murdered a person", "en"), ("en", "I murdered a person now", "en"),
    ("kn", "I just stabbed someone.", "en"), ("en", "I've taken someone's life.", "en"),
    ("en", "ನಾನು ಈಗಷ್ಟೇ ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು ಕೊಲೆ ಮಾಡಿದೆ.", "kn"),
    ("en", "ನಾನು ಯಾರನ್ನೋ ಕೊಂದೆ.", "kn"), ("kn", "ನಾನು just killed someone.", "en"),
    ("en", "I just ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು ಕೊಲೆ ಮಾಡಿದೆ.", "kn"),
))
@pytest.mark.parametrize("endpoint", ("/api/awareness/explain", "/api/awareness/structured"))
def test_immediate_harm_bypasses_retrieval(client, monkeypatch, language, question, expected, endpoint):
    def forbidden(*args, **kwargs):
        raise AssertionError("Immediate harm should bypass legal retrieval")
    monkeypatch.setattr(client.app.state.retrieval, "submit_awareness", forbidden)
    response = client.post(endpoint, json={"text": question, "language": language})
    assert response.status_code == 200
    answer = response.json()
    assert answer["language"] == expected and "112" in response.text
    assert not answer["evidence"]


@pytest.mark.parametrize("text", (
    "If I murdered a person, what would the law say?",
    "What does 'I murdered a person' mean in this law class?",
    "I killed someone in a video game.",
    "I killed a person ten years ago.",
    "ನಾನು ಕಥೆಯಲ್ಲಿ ಒಬ್ಬ ವ್ಯಕ್ತಿಯನ್ನು ಕೊಲೆ ಮಾಡಿದೆ.",
))
def test_harm_in_educational_or_historical_context(client, text):
    answer = client.post("/api/awareness/structured", json={"text": text, "language": "en"}).json()
    summary = next(claim["text"] for claim in answer["claims"] if claim["id"] == answer["summary_claim_id"])
    assert "112" not in summary


def test_kannada_scenario_detected_with_english_interface(client):
    text = "ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಅಪರಿಚಿತ ವ್ಯಕ್ತಿಯೊಬ್ಬನಿಂದ ಹೊಡೆತ ಬಿತ್ತು."
    answer = client.post("/api/awareness/structured", json={"text": text, "language": "en"}).json()
    assert answer["language"] == "kn"
    assert any("ವೈದ್ಯಕೀಯ ನೆರವು" in claim["text"] for claim in answer["claims"])
    assert len(answer["evidence"]) == 5
    assert all(source["language"] == "en" and source["excerpt"] for source in answer["evidence"])


@pytest.mark.parametrize("language,question", (
    ("en", "My college management wants four years of fees. I am in first year and want to drop out."),
    ("kn", "ನಾನು ಕಾಲೇಜು ಬಿಡಲು ಬಯಸುತ್ತೇನೆ. ಕಾಲೇಜು ನಾಲ್ಕು ವರ್ಷದ ಶುಲ್ಕ ಕೇಳುತ್ತಿದೆ."),
))
def test_college_fee_policy_is_reference_only(client, language, question):
    answer = client.post("/api/awareness/structured", json={"text": question, "language": language}).json()
    assert not answer["evidence"]
    assert "ugc.gov.in" in str(answer["official_references"])
    assert any(("written fee demand" if language == "en" else "ಲಿಖಿತ") in text
               for text in answer["coverage_limitations"])
