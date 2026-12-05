"""Isolated metadata and experimental domain inference API."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from .contracts import ScenarioRequest


class ClassifiedDomain(BaseModel):
    label_id: int
    key: str
    score: float


class ClassificationResponse(BaseModel):
    status: Literal["classified", "clarification_required"]
    language: Literal["en", "kn"]
    model_version: str
    taxonomy_version: str
    threshold: float
    labels: list[ClassifiedDomain]
    clarification_question: str | None = None


QUESTIONS = {
    "en": "Could you describe what happened, who was involved, and what help you need?",
    "kn": "ಏನಾಯಿತು, ಯಾರು ಇದರಲ್ಲಿ ಭಾಗಿಯಾಗಿದ್ದರು, ಮತ್ತು ನಿಮಗೆ ಯಾವ ಸಹಾಯ ಬೇಕು ಎಂದು ತಿಳಿಸಬಹುದೇ?",
}


def classifier_router() -> APIRouter:
    router = APIRouter(prefix="/api/ml")

    @router.get("/status")
    def classifier_status(request: Request):
        classifier = request.app.state.domain_classifier
        if classifier is None:
            return {"status": "unavailable", "reason": request.app.state.domain_classifier_reason}
        return {
            "status": "ready", "model_version": classifier.metadata["model_version"],
            "taxonomy_version": classifier.metadata["taxonomy_version"], "device": classifier.device,
            "threshold": classifier.threshold, "model_status": "experimental",
        }

    @router.post("/classify", response_model=ClassificationResponse)
    def classify(scenario: ScenarioRequest, request: Request):
        classifier = request.app.state.domain_classifier
        if classifier is None:
            raise HTTPException(503, "Local classifier unavailable")
        try:
            prediction = classifier.predict(scenario.text, scenario.language)
        except (RuntimeError, ValueError) as error:
            raise HTTPException(503, "Local classifier inference failed") from error
        labels = [
            ClassifiedDomain(label_id=item.label_id, key=classifier.metadata["id2label"][str(item.label_id)],
                             score=item.score)
            for item in prediction.labels
        ]
        return ClassificationResponse(
            status="classified" if labels else "clarification_required",
            language=scenario.language, model_version=prediction.model_version,
            taxonomy_version=prediction.taxonomy_version, threshold=classifier.threshold,
            labels=labels, clarification_question=None if labels else QUESTIONS[scenario.language],
        )

    return router
