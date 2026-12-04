import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as connection:
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))


def schema_version(path: Path) -> int:
    with closing(connect(path)) as connection:
        return connection.execute("SELECT MAX(version) FROM schema_metadata").fetchone()[0]
