# Dataset plan

## Authoritative corpus

Collect official versions from the Legislative Department, India Code, Supreme Court of India, Gazette of India, NALSA and relevant government departments. Review origin, version, jurisdiction, current status and access terms before approval. Record document ID, title, publisher, URL, publication date, effective date, version, retrieval date, SHA-256, verification and supersession. Preserve original text and page or paragraph references.

Review amendment footnote mappings against the source page and provision, accounting for reused numbering, clause anchors and cross-page text. Record uncertain mappings for review. Keep enactment and commencement separate. Judgments need relevance, jurisdiction and status review. Production retrieval must use approved records and versions.

Seed coverage incrementally across fundamental rights, education, labour, property, consumer protection, digital fraud, women, children, family law, criminal law and detention, public services, equality, representation and environment. This corpus is curated.

## ML and evaluation data

Maintain scenario ID, text, en/kn language, labels, provenance, review status and scenario group. Keep paraphrases and translations together across splits. Validate labels, deduplicate and audit class and language balance. Keep synthetic examples separate from legal evidence. Measure precision, recall, micro and macro F1, per-class results, Hamming loss and latency, including language breakdowns. Measure Recall@K, Precision@K, MRR, evidence coverage, citation correctness and latency against keyword and semantic baselines. Use independently reviewed direct questions, scenarios and adversarial inputs.

## Phase 2 corpus snapshot

The [registry](data/metadata/sources.json) verifies official endpoints for the Legislative Department, India Code, Supreme Court of India, Gazette of India and NALSA. A verified organization may have zero ingested files. The [edition manifest](data/metadata/constitution.json) pins the two Constitution PDFs by SHA-256 and records their title-page edition dates, publication years, source URLs, retrieval and verification dates, and scope. Unknown publication days remain null. The [constitution structure assessment](data/metadata/CONSTITUTION_STRUCTURE.md) records the currency check and layout observations.

Store original files under data/raw by document category. The pipeline records physical PDF pages, original extraction-order text and positioned text spans in SQLite, with page-specific quality flags. Scans and legacy glyph layers enter review. The machine-readable quality output and [quality report](data/metadata/EXTRACTION_QUALITY.md) are versioned in data/metadata. Data-derived SQLite files can be rebuilt and are excluded from Git.

Manual import and direct download share one manifest-based ingestion path. Review the official URL, edition and publisher, then pin the exact file digest before marking it verified. Use a distinct version and supersedes_version for a revised edition. Do not reuse the same edition label for changed bytes. Pending editions stay outside the public catalog. Archive PDFs and public metadata separately from later training and evaluation material.

## Phase 3 constitutional extraction

The constitutional structure profile uses the archived English edition's page geometry for PDF pages 32–381. Preserve the Phase 2 page records and PDF bytes. Keep original text, normalized search text, and display superscripts separate. Store position-scoped marker candidates and original footnotes even when association is unresolved. Promotion into public history requires a visual check documented in the [review manifest](data/metadata/constitution-review.json).

See the [mapping and extraction report](data/metadata/CONSTITUTION_MAPPING.md) for counts and the targeted review, and the [Kannada remediation report](data/metadata/KANNADA_REMEDIATION.md) for the font audit.

## Phase 3.1 reference fixtures

The curated development samples and reproducible metrics are in data/evaluation. Distinguish advisory candidates from manually reviewed links in any future exports. Carry source SHA-256, provision scope, PDF position, exact footer, verification status, and audit decision when creating retrieval chunks. The English edition remains the authorized retrieval corpus. The Kannada official PDF stays in its separate source entry.

## Act identities and original Act sources

The Act source manifest records authenticated original links separately from Act identities mentioned in footnotes. Use the pinned Constitution appendix for the local Hundredth Amendment Act. Record Act dates only with verified support and keep them separate from effective dates described in reviewed footnotes. The catalogue gaps and data validation process are documented in the [mobile directory report](data/metadata/PHASE_3_1_MOBILE.md).

## Phase 4 legal knowledge expansion

The proposed classifier taxonomy is in `legal_domains.json`. Stable IDs 0–13 and machine-readable keys are intended for Colab annotation and interchange. The export is version 0.1.0 and awaits approval before use as a final label set. Apply labels independently when their inclusion criteria are satisfied. The overlap lists guide review without automatically adding labels.

Legal references are curated in `data/metadata/legal-catalog.json`. A checked official URL is an official reference. A verified archival edition also requires original bytes, a pinned SHA-256, a retrieval date and review provenance. A verified provision additionally requires a manually reviewed text span and page bounds. Enactment, commencement and lifecycle assessments are recorded separately.

To collect a PDF when direct downloads are unavailable, open its official catalogue entry, download the source PDF, compare it with the official index entry, and prepare a reviewed edition manifest using the existing ingestion format. Import it using the existing CLI. Link the reviewed archive to the legal catalogue using the command documented in README.md. The same workflow preserves original bytes for amendment and judgment collection. Act wording and judgment holdings are left to the official source until local extraction has been reviewed.

### Reviewed statutory section indexing

Archive an independently verified PDF via the existing import command, then link its edition to the catalogue. Open the PDF beside the extractor's stored `document_pages.text` and review the exact section boundaries, including any footnotes within the selected span. Record the archive SHA-256, review date and a provisions array. Each provision uses `reference`, optional `parent_reference` and `heading`, one-based `first_page` and `last_page`, and zero-based Python character offsets `start_offset` and `end_offset`. The end offset is exclusive and is relative to the last page. List parents before children.

Run `python -m backend.app.ingest index-legal-sections <instrument-id> <edition> <review-manifest.json>`. The indexer requires a verified linked edition and checks the original file against its registered hash. It slices the preserved page text, rejects extraction-flagged pages, retains page references and commits the reviewed batch transactionally. Multi-page text is joined with a newline. Compare each slice against the visible official PDF before signing off. To correct a published span, use a reviewed edition or a deliberate review migration.

### Acquisition queue

The following exact official endpoints were found through indexed India Code material. Direct local acquisition remains pending. Use the archive import process once the original bytes can be obtained and independently verified.

- [Consumer Protection Act PDF](https://www.indiacode.nic.in/bitstream/123456789/15256/1/eng201935.pdf)
- [Legal Services Authorities Act PDF](https://www.indiacode.nic.in/bitstream/123456789/19731/1/book_for_upload.pdf)
- [Bharatiya Nyaya Sanhita PDF](https://www.indiacode.nic.in/bitstream/123456789/20062/1/a202345.pdf)
- [Motor Vehicles Act PDF](https://www.indiacode.nic.in/bitstream/123456789/1798/1/eng.pdf)
- [Right to Information Act PDF](https://www.indiacode.nic.in/bitstream/123456789/2065/1/aA2005-22.pdf)
- [Right of Children to Free and Compulsory Education Act PDF](https://www.indiacode.nic.in/bitstream/123456789/19958/1/rte2009_eng.pdf)

### Additional official acquisition candidates

- [Code of Civil Procedure PDF](https://www.indiacode.nic.in/bitstream/123456789/2191/1/aA1908-05.pdf)
- [Industrial Relations Code PDF](https://www.indiacode.nic.in/bitstream/123456789/22040/1/A2020-35.pdf)
- [Hindu Marriage Act PDF](https://www.indiacode.nic.in/bitstream/123456789/1560/1/A1955-25.pdf)
- [Transfer of Property Act PDF](https://www.indiacode.nic.in/bitstream/123456789/2338/1/A1882-04.pdf)
- [Banking Regulation Act PDF](https://www.indiacode.nic.in/bitstream/123456789/1885/1/A1949-10.pdf)
