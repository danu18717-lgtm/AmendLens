import os
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend.app.local_classifier import select_labels
from backend.app.main import create_app
from backend.app.model_artifacts import install_archive, validate_manifest


def test_published_threshold_and_empty_output():
    selected = select_labels([.349, .35, .6, *([.01] * 11)], .35)
    assert [score.label_id for score in selected] == [2, 1]
    assert select_labels([.34] * 14, .35) == ()
    with pytest.raises(ValueError, match="probability"):
        select_labels([float("nan")] * 14, .35)


def test_unapproved_archive_is_rejected_before_installation(tmp_path):
    source = tmp_path / "not-a-model.zip"
    source.write_bytes(b"not a model")
    destination = tmp_path / "installed"
    with pytest.raises(ValueError, match="SHA-256"):
        install_archive(source, destination)
    assert not destination.exists()
    with pytest.raises(ValueError, match="required"):
        validate_manifest({"../model.safetensors": "0" * 64})


def test_unconfigured_model_preserves_legacy_submit(tmp_path, monkeypatch):
    monkeypatch.delenv("AMENDLENS_MODEL_DIR", raising=False)
    with TestClient(create_app(tmp_path / "test.sqlite3")) as client:
        assert client.get("/api/ml/status").json() == {"status": "unavailable", "reason": "model_not_configured"}
        request = {"text": "My wages are missing.", "language": "en"}
        assert client.post("/api/ml/classify", json=request).status_code == 503
        legacy = client.post("/api/scenarios", json=request)
        assert legacy.status_code == 200 and legacy.json()["evidence"] == []
        invalid = client.post("/api/ml/classify", json={"text": "do not echo this", "language": "fr"})
        assert invalid.status_code == 422 and "do not echo this" not in invalid.text


def test_configured_model_real_bilingual_inference(tmp_path):
    path = os.getenv("AMENDLENS_MODEL_DIR")
    if not path or not Path(path).is_dir():
        pytest.skip("A verified local model is required for real inference")
    with TestClient(create_app(tmp_path / "ml.sqlite3")) as client:
        status = client.get("/api/ml/status").json()
        assert status["status"] == "ready", status
        assert status["threshold"] == .35
        for language, text in (("en", "My employer did not pay my wages this month."),
                               ("kn", "ಈ ತಿಂಗಳು ಕೆಲಸ ಮಾಡಿದ ಸಂಬಳವನ್ನು ಉದ್ಯೋಗದಾತರು ಕೊಟ್ಟಿಲ್ಲ.")):
            response = client.post("/api/ml/classify", json={"text": text, "language": language})
            assert response.status_code == 200, response.text
            output = response.json()
            assert output["language"] == language and output["status"] == "classified"
            assert "employment_labour" in {item["key"] for item in output["labels"]}
            assert all(item["score"] >= status["threshold"] for item in output["labels"])
        results = [
            client.post("/api/ml/classify", json={"text": text, "language": language}).json()
            for language, text in (("en", "What colour is this flower?"), ("kn", "ಈ ಹೂವಿನ ಬಣ್ಣ ಯಾವುದು?"))
        ]
        assert all(row["status"] == "clarification_required" and row["labels"] == []
                   and row["clarification_question"] for row in results), results

def test_installer_rejects_traversal_even_after_archive_hash_matches(tmp_path, monkeypatch):
    from zipfile import ZipFile

    from backend.app import model_artifacts

    source = tmp_path / "malformed.zip"
    with ZipFile(source, "w") as archive:
        archive.writestr("../outside.txt", "archive traversal fixture")
    monkeypatch.setattr(model_artifacts, "ARCHIVE_SHA256", model_artifacts.sha256(source))
    with pytest.raises(ValueError, match="Unsafe or duplicate ZIP member"):
        install_archive(source, tmp_path / "installed")
    assert not (tmp_path / "outside.txt").exists()
    assert not (tmp_path / "installed").exists()
