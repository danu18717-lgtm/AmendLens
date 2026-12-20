import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .awareness import Awareness, awareness_router
from .llm_providers import Settings
from .classifier_api import classifier_router
from .local_classifier import LocalDomainClassifier
from .constitution_api import constitution_router
from .contracts import HealthResponse, KnowledgeResponse, ScenarioRequest, ScenarioResponse
from .discovery_api import discovery_router
from .database import DATA, default_database, initialize, is_readonly_database, schema_version
from .retrieval_api import RetrievalRuntime, retrieval_router
from .legal_catalogue import legal_router
from .knowledge import knowledge_catalog
from .public_deployment import PublicAPILimits, PublicDeployment
from .structured_awareness import StructuredAwarenessResponse


def create_app(database_path: Path | None = None) -> FastAPI:
    path = database_path if database_path is not None else default_database()
    origins = [origin.strip() for origin in os.getenv("AMENDLENS_CORS_ORIGINS", "").split(",") if origin.strip()]
    if os.getenv("AMENDLENS_PUBLIC_MODE", "false").strip().lower() in {"true", "1"}:
        for cap_origin in ("https://localhost", "http://localhost", "capacitor://localhost"):
            if cap_origin not in origins:
                origins.append(cap_origin)
        for vercel_key in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL", "VERCEL_URL"):
            host = os.getenv(vercel_key, "").strip().removeprefix("https://").removeprefix("http://").strip("/")
            if host and f"https://{host}" not in origins:
                origins.append(f"https://{host}")
    deployment = PublicDeployment.from_env(origins)

    @asynccontextmanager
    async def lifespan(running_app: FastAPI):
        retrieval = RetrievalRuntime(path)
        running_app.state.retrieval = retrieval
        try:
            if deployment:
                loaded = Settings.from_env() if deployment.allow_groq else Settings()
                running_app.state.awareness = Awareness(loaded if loaded.provider == "groq" else Settings())
            else:
                running_app.state.awareness = Awareness(Settings.from_env())
        except ValidationError:
            logging.getLogger(__name__).warning("Invalid LLM configuration. Awareness uses deterministic mode.")
            running_app.state.awareness = Awareness(Settings())
        if not is_readonly_database(path):
            initialize(path)
            if database_path is None:
                from .constitution_index import build_constitution_index
                from .knowledge import seed_knowledge
                from .legal_catalogue import seed_legal_catalogue
                from .statutory_seed import seed_reviewed_statutes

                seed_knowledge(path)
                build_constitution_index(path)
                seed_legal_catalogue(path)
                seed_reviewed_statutes(path, DATA)
        running_app.state.domain_classifier_reason = "model_not_configured"
        model_path = os.getenv("AMENDLENS_MODEL_DIR")
        if model_path:
            try:
                running_app.state.domain_classifier = LocalDomainClassifier(Path(model_path).expanduser())
                running_app.state.domain_classifier_reason = None
            except Exception:
                logging.getLogger(__name__).exception("Local classifier failed to load")
                running_app.state.domain_classifier_reason = "model_load_failed"
        try:
            retrieval.initialize()
            chunks = len(retrieval.service.corpus.evidence) if retrieval.service else 0
            logging.getLogger(__name__).info(
                "AmendLens ready: chunks=%d semantic=%s provider=%s public=%s",
                chunks,
                retrieval.model_status,
                running_app.state.awareness.settings.provider,
                bool(deployment),
            )
        except (OSError, ValueError, sqlite3.Error):
            logging.getLogger(__name__).exception("Evidence retrieval snapshot could not be initialized")
        try:
            yield
        finally:
            retrieval.close()
            running_app.state.domain_classifier = None

    app = FastAPI(title="AmendLens", version="0.3.0", lifespan=lifespan,
                  **({"docs_url": None, "redoc_url": None, "openapi_url": None} if deployment else {}))
    app.state.domain_classifier = None
    app.state.domain_classifier_reason = "model_not_configured"
    if deployment:
        app.add_middleware(PublicAPILimits, deployment=deployment)
    else:
        from .review_admin import admin_router

        app.include_router(classifier_router())
        app.include_router(retrieval_router())
        app.include_router(admin_router(path))
    app.include_router(awareness_router())
    app.include_router(constitution_router(path))
    app.include_router(discovery_router(path))
    app.include_router(legal_router(path))
    if origins:
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                           allow_headers=["Content-Type"])

    @app.exception_handler(RequestValidationError)
    async def validation_error(_, error: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": item["loc"], "type": item["type"]} for item in error.errors()
        ]})

    @app.get("/api/health")
    def health() -> HealthResponse:
        status = knowledge_catalog(path)["status"]
        return HealthResponse(schema_version=schema_version(path), knowledge_status=status)

    if not deployment:
        @app.get("/api/startup", include_in_schema=False)
        def startup_identity() -> dict[str, str | None]:
            return {"instance": os.getenv("AMENDLENS_STARTUP_ID"),
                    "structured_awareness": StructuredAwarenessResponse.model_fields["schema_version"].default}


    @app.get("/api/knowledge")
    def knowledge() -> KnowledgeResponse:
        return KnowledgeResponse.model_validate(knowledge_catalog(path))

    @app.post("/api/scenarios")
    def submit_scenario(request: ScenarioRequest) -> ScenarioResponse:
        return ScenarioResponse(language=request.language, evidence=[])

    return app


app = create_app()
