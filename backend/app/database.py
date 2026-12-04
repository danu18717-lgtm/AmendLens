import os
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")
KNOWLEDGE_SCHEMA = Path(__file__).with_name("knowledge_schema.sql")
CONSTITUTION_SCHEMA = Path(__file__).with_name("constitution_schema.sql")
LEGAL_SCHEMA = Path(__file__).with_name("legal_schema.sql")
REVIEW_SCHEMA = Path(__file__).with_name("review_schema.sql")
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def default_database() -> Path:
    return Path(os.getenv("AMENDLENS_DB_PATH", str(ROOT / "backend" / "data" / "amendlens.sqlite3")))


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path, timeout=20)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as connection:
        statements = [schema.read_text(encoding="utf-8") for schema in (SCHEMA, KNOWLEDGE_SCHEMA, CONSTITUTION_SCHEMA, REVIEW_SCHEMA, LEGAL_SCHEMA)]
        connection.executescript("BEGIN IMMEDIATE;\n" + "\n".join(statements) + "\nCOMMIT;")


def schema_version(path: Path) -> int:
    with closing(connect(path)) as connection:
        return connection.execute("SELECT MAX(version) FROM schema_metadata").fetchone()[0]
