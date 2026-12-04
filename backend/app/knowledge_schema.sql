CREATE TABLE IF NOT EXISTS official_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    verification TEXT NOT NULL CHECK (verification IN ('pending','verified','rejected')),
    checked_on TEXT
);

CREATE TABLE IF NOT EXISTS ingested_documents (
    source_version_id INTEGER PRIMARY KEY REFERENCES source_versions(id),
    source_id TEXT NOT NULL REFERENCES official_sources(id),
    category TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE,
    raw_file TEXT NOT NULL,
    edition_as_of TEXT,
    publication_year INTEGER,
    languages_json TEXT NOT NULL,
    amendments_through INTEGER,
    verified_on TEXT,
    verification_notes TEXT,
    page_count INTEGER NOT NULL CHECK (page_count > 0),
    review_page_count INTEGER NOT NULL CHECK (review_page_count BETWEEN 0 AND page_count),
    pdf_metadata_json TEXT NOT NULL,
    extractor_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_pages (
    source_version_id INTEGER NOT NULL REFERENCES ingested_documents(source_version_id),
    page_number INTEGER NOT NULL CHECK (page_number > 0),
    page_label TEXT,
    text TEXT NOT NULL,
    spans_json TEXT NOT NULL,
    review_flags_json TEXT NOT NULL,
    PRIMARY KEY (source_version_id, page_number)
);

INSERT OR IGNORE INTO schema_metadata VALUES (2);
