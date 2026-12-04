CREATE TABLE IF NOT EXISTS constitution_index (
    source_version_id INTEGER PRIMARY KEY REFERENCES source_versions(id),
    revision TEXT NOT NULL,
    statistics TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS constitution_units (
    source_version_id INTEGER NOT NULL REFERENCES constitution_index(source_version_id) ON DELETE CASCADE,
    reference TEXT NOT NULL,
    parent TEXT,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    original_text TEXT NOT NULL,
    normalized_text TEXT NOT NULL,
    first_page INTEGER NOT NULL,
    last_page INTEGER NOT NULL,
    printed_page TEXT,
    omitted INTEGER NOT NULL,
    PRIMARY KEY (source_version_id, reference),
    FOREIGN KEY (source_version_id,parent) REFERENCES constitution_units(source_version_id,reference)
);
CREATE TABLE IF NOT EXISTS constitution_unit_display (
    source_version_id INTEGER NOT NULL,
    reference TEXT NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (source_version_id,reference),
    FOREIGN KEY (source_version_id,reference) REFERENCES constitution_units(source_version_id,reference) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS constitution_notes (
    id INTEGER PRIMARY KEY,
    source_version_id INTEGER NOT NULL REFERENCES constitution_index(source_version_id) ON DELETE CASCADE,
    page INTEGER NOT NULL,
    last_page INTEGER NOT NULL,
    printed_page TEXT,
    ordinal INTEGER NOT NULL,
    marker TEXT,
    original_text TEXT NOT NULL,
    candidates TEXT NOT NULL,
    status TEXT NOT NULL,
    UNIQUE(source_version_id,page,ordinal)
);
CREATE TABLE IF NOT EXISTS constitution_changes (
    id INTEGER PRIMARY KEY,
    note_id INTEGER NOT NULL REFERENCES constitution_notes(id) ON DELETE CASCADE,
    amendment_number INTEGER NOT NULL,
    act_name TEXT NOT NULL,
    amendment_year INTEGER NOT NULL,
    effective_date TEXT,
    section TEXT,
    operation TEXT,
    target TEXT,
    status TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS constitution_changes_amendment ON constitution_changes(status,amendment_number);
INSERT OR IGNORE INTO schema_metadata VALUES (3);
