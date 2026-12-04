CREATE TABLE IF NOT EXISTS review_assessments (
    note_id INTEGER PRIMARY KEY REFERENCES constitution_notes(id) ON DELETE CASCADE,
    category TEXT NOT NULL, rule TEXT NOT NULL, reason TEXT NOT NULL, markers_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review_audit (
    id INTEGER PRIMARY KEY, source_version_id INTEGER NOT NULL REFERENCES source_versions(id),
    page INTEGER NOT NULL, ordinal INTEGER NOT NULL, note_hash TEXT NOT NULL,
    action TEXT NOT NULL, target TEXT, amendment INTEGER, justification TEXT NOT NULL,
    reviewer TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS review_audit_anchor ON review_audit(source_version_id,page,ordinal,id);
