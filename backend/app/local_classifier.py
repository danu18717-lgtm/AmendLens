"""Offline, CPU-first XLM-R inference for candidate legal-domain routing."""
from pathlib import Path
import math
from threading import Lock

from .domain_inference import DomainPrediction, DomainScore
from .model_artifacts import validate_installation


def select_labels(scores, threshold: float) -> tuple[DomainScore, ...]:
    if len(scores) != 14 or any(not math.isfinite(score) or not 0 <= score <= 1 for score in scores):
        raise ValueError("Invalid classifier probability vector")
    return tuple(sorted(
        (DomainScore(i, score) for i, score in enumerate(scores) if score >= threshold),
        key=lambda result: (-result.score, result.label_id),
    ))


class LocalDomainClassifier:
    def __init__(self, path: Path):
        self.metadata = validate_installation(path)
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        model_path = path / "model"
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_path, local_files_only=True, trust_remote_code=False, use_fast=True,
        )
        self.model, loading = AutoModelForSequenceClassification.from_pretrained(
            model_path, local_files_only=True, trust_remote_code=False,
            use_safetensors=True, output_loading_info=True,
        )
        if any(loading.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs",
                                            "conversion_errors")):
            raise ValueError("Local classifier weights did not load exactly")
        if (not self.tokenizer.is_fast or self.model.config.num_labels != self.metadata["num_labels"]
                or sum(p.numel() for p in self.model.parameters()) != self.metadata["total_parameters"]):
            raise ValueError("Loaded model and tokenizer do not match exported metadata")
        self.model.eval()
        self.lock = Lock()
        self.device = "cpu"
        self.threshold = self.metadata["classification_threshold"]

    def predict(self, text: str, language: str) -> DomainPrediction:
        if language not in self.metadata["supported_languages"]:
            raise ValueError("Unsupported classifier language")
        with self.lock, self.torch.inference_mode():
            inputs = self.tokenizer(
                text, return_tensors="pt", truncation=True, max_length=self.metadata["max_sequence_length"],
            )
            logits = self.model(**inputs).logits
            if tuple(logits.shape) != (1, 14):
                raise ValueError("Unexpected classifier output shape")
            scores = logits[0].sigmoid().tolist()
        return DomainPrediction(
            model_version=self.metadata["model_version"],
            taxonomy_version=self.metadata["taxonomy_version"],
            labels=select_labels(scores, self.threshold),
        )
