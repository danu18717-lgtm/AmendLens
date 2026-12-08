CREATE TABLE IF NOT EXISTS legal_instruments (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('act','rule','regulation','judgment','remedy','legal_aid')),
    title TEXT NOT NULL,
    domain_id INTEGER NOT NULL CHECK (domain_id >= 0),
    jurisdiction TEXT NOT NULL,
    enacted_on TEXT,
    commencement_on TEXT,
    lifecycle TEXT NOT NULL CHECK (lifecycle IN ('unassessed','current','repealed','superseded')),
    operation TEXT NOT NULL CHECK (operation IN ('unassessed','not_commenced','partial','in_force'))
);
CREATE TABLE IF NOT EXISTS legal_source_editions (
    instrument_id TEXT NOT NULL REFERENCES legal_instruments(id),
    edition TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES official_sources(id),
    official_url TEXT NOT NULL,
    retrieved_on TEXT,
    verified_on TEXT,
    source_status TEXT NOT NULL CHECK (source_status IN ('pending','official_reference','verified_document')),
    sha256 TEXT,
    document_version_id INTEGER REFERENCES ingested_documents(source_version_id),
    CHECK (source_status != 'verified_document' OR
        (sha256 IS NOT NULL AND length(sha256) = 64 AND retrieved_on IS NOT NULL AND document_version_id IS NOT NULL)),
    PRIMARY KEY (instrument_id, edition)
);
CREATE TABLE IF NOT EXISTS legal_provisions (
    instrument_id TEXT NOT NULL,
    edition TEXT NOT NULL,
    reference TEXT NOT NULL,
    parent_reference TEXT,
    heading TEXT,
    exact_text TEXT NOT NULL,
    first_page INTEGER NOT NULL CHECK (first_page > 0),
    last_page INTEGER NOT NULL CHECK (last_page >= first_page),
    verified_on TEXT,
    PRIMARY KEY (instrument_id, edition, reference),
    FOREIGN KEY (instrument_id, edition) REFERENCES legal_source_editions(instrument_id, edition),
    FOREIGN KEY (instrument_id, edition, parent_reference) REFERENCES legal_provisions(instrument_id, edition, reference)
);
CREATE TABLE IF NOT EXISTS reviewed_provision_commencement (
    instrument_id TEXT NOT NULL,
    edition TEXT NOT NULL,
    reference TEXT NOT NULL,
    commenced_on TEXT NOT NULL,
    official_notice TEXT NOT NULL,
    PRIMARY KEY (instrument_id, edition, reference),
    FOREIGN KEY (instrument_id, edition, reference) REFERENCES legal_provisions(instrument_id, edition, reference)
);
CREATE TABLE IF NOT EXISTS legal_provision_relationships (
    instrument_id TEXT NOT NULL,
    edition TEXT NOT NULL,
    reference TEXT NOT NULL,
    target_instrument_id TEXT NOT NULL,
    target_edition TEXT NOT NULL,
    target_reference TEXT NOT NULL,
    relationship TEXT NOT NULL,
    evidence_url TEXT NOT NULL,
    verified_on TEXT,
    PRIMARY KEY (instrument_id, edition, reference, target_instrument_id, target_edition, target_reference, relationship),
    FOREIGN KEY (instrument_id, edition, reference) REFERENCES legal_provisions(instrument_id, edition, reference),
    FOREIGN KEY (target_instrument_id, target_edition, target_reference) REFERENCES legal_provisions(instrument_id, edition, reference)
);
