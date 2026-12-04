import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .contracts import HealthResponse, ScenarioRequest, ScenarioResponse
from .database import initialize, schema_version


def create_app(database_path: Path | None = None) -> FastAPI:
    path = database_path or Path(
        os.getenv("AMENDLENS_DB_PATH", str(Path(__file__).resolve().parents[1] / "data" / "amendlens.sqlite3"))
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize(path)
        yield

    app = FastAPI(title="AmendLens", version="0.1.0", lifespan=lifespan)
    origins = [origin.strip() for origin in os.getenv("AMENDLENS_CORS_ORIGINS", "").split(",") if origin.strip()]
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
        return HealthResponse(schema_version=schema_version(path))

    @app.post("/api/scenarios")
    def submit_scenario(request: ScenarioRequest) -> ScenarioResponse:
        return ScenarioResponse(language=request.language, evidence=[])

    return app


app = create_app()
