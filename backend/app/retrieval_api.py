"""Versioned evidence retrieval endpoints, with bounded local inference concurrency."""
import asyncio
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from hashlib import sha256
import logging
import os
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field
from typing import Literal

from .contracts import ScenarioRequest
from .database import DATA
from .retrieval import Retrieval
from .retrieval_corpus import load_corpus

LOGGER = logging.getLogger(__name__)


class SearchRequest(ScenarioRequest):
    limit: int = Field(default=5, ge=1, le=10)
    mode: Literal["bm25", "semantic", "hybrid", "hybrid_guided"] = "hybrid_guided"


class RetrievalRuntime:
    def __init__(self, database):
        self.database = database
        self.service = None
        self.model_status = "not_configured"
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="retrieval")
        self.lock = Lock()
        self._awareness_lock = Lock()
        self._awareness_job: tuple[bytes, object, Future] | None = None

    def initialize(self, *, constitution_only=False):
        corpus = load_corpus(self.database, DATA)
        if not corpus.evidence:
            LOGGER.error(
                "Retrieval corpus loaded 0 evidence chunks (exclusions=%d)",
                len(corpus.exclusions),
            )
            self.service = Retrieval(corpus)
            return
        indexed_corpus = corpus
        if constitution_only:
            corpus = corpus.constitutional_snapshot()
        self.service = Retrieval(corpus)
        from .llm_providers import load_local_env

        load_local_env()
        model = os.getenv("AMENDLENS_EMBEDDING_DIR")
        cf_account = os.getenv("AMENDLENS_CF_ACCOUNT_ID", "").strip()
        cf_token = os.getenv("AMENDLENS_CF_API_TOKEN", "").strip()
        configured_vectors = os.getenv("AMENDLENS_VECTOR_DIR")
        if configured_vectors:
            index = Path(configured_vectors)
        elif (DATA.parent / "artifacts" / "retrieval" / "vectors.f32").is_file():
            index = DATA.parent / "artifacts" / "retrieval"
        else:
            index = DATA.parent / "runtime" / "retrieval"

        if model and corpus.evidence:
            try:
                from .retrieval_vectors import DenseEncoder, DenseIndex
                if not (index / "manifest.json").is_file() or not (index / "vectors.f32").is_file():
                    raise ValueError("Build the semantic index offline before enabling it")
                self.service = Retrieval(corpus, DenseIndex(indexed_corpus, DenseEncoder(Path(model)), index,
                                                            constitution_only=constitution_only))
                self.model_status = "ready"
            except (OSError, ValueError, KeyError, RuntimeError, ImportError, TypeError):
                LOGGER.warning("Configured semantic index could not be loaded. BM25 remains available.")
                self.model_status = "unavailable"
        elif cf_account and cf_token and corpus.evidence:
            try:
                import json
                from .retrieval_vectors import NumpyDenseIndex, RemoteDenseEncoder

                manifest_file = index / "manifest.json"
                if not manifest_file.is_file() or not (index / "vectors.f32").is_file():
                    raise ValueError("Vector index files missing for remote dense index")
                model_fingerprint = json.loads(manifest_file.read_text(encoding="utf-8"))["descriptor"]["model"]
                encoder = RemoteDenseEncoder(cf_account, cf_token, model_fingerprint)
                self.service = Retrieval(
                    corpus,
                    NumpyDenseIndex(indexed_corpus, encoder, index, constitution_only=constitution_only),
                )
                self.model_status = "ready"
            except (OSError, ValueError, KeyError, RuntimeError, ImportError, TypeError):
                LOGGER.warning("Remote semantic index could not be initialized. BM25 remains available.")
                self.model_status = "unavailable"

    def submit(self, attempt, *args):
        if not self.lock.acquire(blocking=False):
            raise HTTPException(503, "Retrieval busy", headers={"Retry-After": "1"})
        try:
            future = self.worker.submit(attempt, *args)
        except BaseException:
            self.lock.release()
            raise
        future.add_done_callback(lambda _: self.lock.release())
        return future

    def submit_awareness(self, text, language, classifier):
        """Share only currently running work for identical local awareness inputs."""
        service = self.service
        if service is None:
            raise HTTPException(503, "Retrieval corpus unavailable")
        key = sha256(f"{language}\0{text}".encode("utf-8")).digest()
        with self._awareness_lock:
            job = self._awareness_job
            if job and job[0] == key and job[1] is classifier and not job[2].done():
                return job[2]

            def search():
                return service.search(text, language, 5, classifier, mode="hybrid_guided")

            future = self.submit(search)
            self._awareness_job = (key, classifier, future)

        def clear(completed):
            with self._awareness_lock:
                if self._awareness_job and self._awareness_job[2] is completed:
                    self._awareness_job = None

        future.add_done_callback(clear)
        return future

    def close(self):
        self.worker.shutdown(wait=False, cancel_futures=True)


def retrieval_router():
    router = APIRouter(prefix="/api/retrieval", tags=["Evidence retrieval"])

    @router.get("/status")
    def status(request: Request):
        runtime = request.app.state.retrieval
        service = runtime.service
        counts = Counter(item.kind for item in service.corpus.evidence) if service else {}
        return {
            "api_version": "1", "status": "ready" if counts else "retrieval_unavailable",
            "bm25": bool(counts), "semantic": runtime.model_status, "evidence_counts": dict(counts),
            "reference_only_counts": dict(Counter(ref["kind"] for ref in service.corpus.references)) if service else {},
            "corpus_fingerprint": service.corpus.fingerprint if service else None,
            "embedding_model_version": service.semantic.version if service and service.semantic else None,
        }

    @router.post("/search")
    async def search(params: SearchRequest, request: Request):
        runtime = request.app.state.retrieval

        def retrieve():
            service = runtime.service
            if service is None:
                raise HTTPException(503, "Retrieval corpus unavailable")
            return service.search(params.text, params.language, params.limit,
                                  request.app.state.domain_classifier, mode=params.mode)

        try:
            return await asyncio.wait_for(asyncio.wrap_future(runtime.submit(retrieve)), timeout=15)
        except TimeoutError as error:
            raise HTTPException(503, "Retrieval timeout") from error

    return router
