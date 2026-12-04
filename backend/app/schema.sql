CREATE TABLE IF NOT EXISTS schema_metadata (
    version INTEGER PRIMARY KEY CHECK (version > 0)
);
INSERT OR IGNORE INTO schema_metadata VALUES (1);

CREATE TABLE IF NOT EXISTS source_versions (
    id INTEGER PRIMARY KEY,
    document_key TEXT NOT NULL,
    title TEXT NOT NULL,
    publisher TEXT NOT NULL,
    official_url TEXT NOT NULL,
    version TEXT NOT NULL,
    publication_date TEXT,
    effective_date TEXT,
    retrieved_at TEXT NOT NULL,
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    jurisdiction TEXT NOT NULL,
    verification TEXT NOT NULL CHECK (verification IN ('pending', 'verified', 'rejected')),
    supersedes_id INTEGER REFERENCES source_versions(id),
    UNIQUE (document_key, version)
);

CREATE TABLE IF NOT EXISTS provisions (
    id INTEGER PRIMARY KEY,
    source_version_id INTEGER NOT NULL REFERENCES source_versions(id),
    parent_id INTEGER REFERENCES provisions(id),
    kind TEXT NOT NULL CHECK (kind IN ('part','chapter','article','clause','subclause','schedule','section','paragraph')),
    reference TEXT NOT NULL,
    title TEXT,
    original_text TEXT NOT NULL,
    first_page INTEGER CHECK (first_page > 0),
    last_page INTEGER CHECK (last_page >= first_page),
    UNIQUE (source_version_id, reference)
);

CREATE TABLE IF NOT EXISTS amendments (
    number INTEGER PRIMARY KEY CHECK (number > 0),
    act_name TEXT NOT NULL,
    year INTEGER NOT NULL,
    enactment_date TEXT
);

CREATE TABLE IF NOT EXISTS constitutional_footnotes (
    id INTEGER PRIMARY KEY,
    source_version_id INTEGER NOT NULL REFERENCES source_versions(id),
    page INTEGER NOT NULL CHECK (page > 0),
    last_page INTEGER CHECK (last_page >= page),
    marker TEXT NOT NULL,
    original_text TEXT NOT NULL,
    UNIQUE (source_version_id, page, marker)
);

CREATE TABLE IF NOT EXISTS amendment_mappings (
    id INTEGER PRIMARY KEY,
    footnote_id INTEGER NOT NULL REFERENCES constitutional_footnotes(id),
    provision_id INTEGER REFERENCES provisions(id),
    amendment_number INTEGER REFERENCES amendments(number),
    operation TEXT,
    amendment_section TEXT,
    effective_date TEXT,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending','verified','rejected')),
    CHECK (review_status != 'verified' OR (provision_id IS NOT NULL AND amendment_number IS NOT NULL))
);
