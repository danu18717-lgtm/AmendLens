from dataclasses import replace

from fastapi.testclient import TestClient

from backend.app.database import initialize
from backend.app.legal_catalogue import seed_legal_catalogue
from backend.app.main import create_app
from backend.app.retrieval import Retrieval
from backend.tests.test_awareness import record


def test_statutory_scenario_reference_navigation(tmp_path):
    cases = (
        ("My friend got beaten by an unknown person.", "en", ("20062", "20099")),
        ("Police are demanding money from me.", "en", ("1558",)),
        ("My employer is not paying my salary.", "en", ("15793",)),
        ("Someone cheated me online.", "en", ("1999", "20062")),
        ("A shopkeeper refuses to refund my money.", "en", ("15256",)),
        ("ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಯಾರೋ ಹೊಡೆದಿದ್ದಾರೆ.", "kn", ("20062", "20099")),
        ("ಪೊಲೀಸ್ ನನ್ನಿಂದ ಹಣ ಕೇಳುತ್ತಿದ್ದಾರೆ.", "kn", ("1558",)),
        ("ನನ್ನ ಸಂಬಳ ಕೊಟ್ಟಿಲ್ಲ.", "kn", ("15793",)),
        ("ಆನ್‌ಲೈನ್‌ನಲ್ಲಿ ನನಗೆ ವಂಚನೆ ಮಾಡಿದರು.", "kn", ("1999", "20062")),
        ("ಅಂಗಡಿ ಹಣ ಮರುಪಾವತಿ ಮಾಡುತ್ತಿಲ್ಲ.", "kn", ("15256",)),
    )
    database = tmp_path / "scenario.sqlite3"
    initialize(database)
    seed_legal_catalogue(database)
    app = create_app(database)
    with TestClient(app) as client:
        runtime = app.state.retrieval
        runtime.service = Retrieval(replace(runtime.service.corpus, evidence=(record(),)))
        for text, language, expected in cases:
            response = client.post("/api/awareness/structured", json={"text": text, "language": language})
            assert response.status_code == 200, text
            answer = response.json()
            assert answer["language"] == language
            assert answer["status"] in {"insufficient_verified_evidence", "unsupported_legal_domain"}, text
            assert not answer["evidence"] and not answer["statutory_provisions"], text
            assert answer["coverage_limitations"], text
            assert {ref["official_url"].split("?")[0].split("/")[-1] for ref in answer["official_references"]} == set(expected), text
            assert all(ref["status"] == "reference_only" for ref in answer["official_references"])
