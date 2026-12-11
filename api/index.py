"""Vercel Serverless FastAPI entrypoint for unified AmendLens hosting."""
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

os.environ.setdefault("AMENDLENS_PUBLIC_MODE", "true")
os.environ.setdefault("AMENDLENS_DB_READONLY", "true")
os.environ.setdefault("AMENDLENS_DB_PATH", str(ROOT / "runtime" / "amendlens.sqlite3"))
os.environ.setdefault("AMENDLENS_VECTOR_DIR", str(ROOT / "runtime" / "retrieval"))
os.environ.setdefault("AMENDLENS_PUBLIC_REQUESTS_PER_MINUTE", "120")
os.environ.setdefault("AMENDLENS_PUBLIC_MAX_BODY_BYTES", "65536")
os.environ.setdefault("AMENDLENS_PUBLIC_INFERENCE_REQUESTS", "4")
os.environ.setdefault("AMENDLENS_LLM_ALLOW_BILLABLE", "false")

has_groq = bool(os.getenv("GROQ_API_KEY", "").strip())
os.environ.setdefault("AMENDLENS_PUBLIC_ALLOW_GROQ", "true" if has_groq else "false")
os.environ.setdefault("AMENDLENS_LLM_PROVIDER", "groq" if has_groq else "disabled")

from backend.app.main import create_app

app = create_app()
