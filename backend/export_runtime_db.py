"""Create a compact, verified read-only SQLite snapshot for serverless deployment.

Preserves backend/data/amendlens.sqlite3 untouched while stripping only PDF page
bounding-box coordinate blobs (document_pages.spans_json) unused at serving time.
"""
from contextlib import closing
import hashlib
from pathlib import Path
import shutil
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "backend" / "data" / "amendlens.sqlite3"
RUNTIME_DIR = ROOT / "runtime"
TARGET_DB = RUNTIME_DIR / "amendlens.sqlite3"
SOURCE_RETRIEVAL = ROOT / "artifacts" / "retrieval"
TARGET_RETRIEVAL = RUNTIME_DIR / "retrieval"


def export_runtime_artifacts() -> None:
    if not SOURCE_DB.is_file():
        raise FileNotFoundError(f"Source database missing: {SOURCE_DB}")
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    tmp_db = RUNTIME_DIR / "amendlens.sqlite3.tmp"
    tmp_db.unlink(missing_ok=True)

    # Copy cleanly via SQLite backup API, then clear spans_json only.
    with closing(sqlite3.connect(f"file:{SOURCE_DB.as_posix()}?mode=ro", uri=True)) as src:
        with closing(sqlite3.connect(tmp_db)) as dst:
            src.backup(dst)
    with closing(sqlite3.connect(tmp_db)) as dst:
        dst.execute("UPDATE document_pages SET spans_json = '[]'")
        dst.commit()
        dst.execute("VACUUM")
    tmp_db.replace(TARGET_DB)

    TARGET_RETRIEVAL.mkdir(parents=True, exist_ok=True)
    for name in ("vectors.f32", "manifest.json"):
        src_file = SOURCE_RETRIEVAL / name
        if not src_file.is_file():
            raise FileNotFoundError(f"Missing retrieval artifact: {src_file}")
        shutil.copy2(src_file, TARGET_RETRIEVAL / name)

    print(f"Runtime SQLite size: {TARGET_DB.stat().st_size / (1024 * 1024):.2f} MB ({TARGET_DB})")
    for name in ("vectors.f32", "manifest.json"):
        p = TARGET_RETRIEVAL / name
        digest = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        print(f"Copied {p.name}: {p.stat().st_size / (1024 * 1024):.2f} MB (sha256={digest}...)")


if __name__ == "__main__":
    export_runtime_artifacts()
