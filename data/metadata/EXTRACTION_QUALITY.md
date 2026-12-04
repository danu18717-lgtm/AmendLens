# Extraction quality report

Run on 4 December 2026 with PyMuPDF 1.28.2. The original PDFs passed checksum, header, EOF, password and parser-repair checks. Page accounting uses the one-based physical PDF index. Full output with every flagged page is in [extraction-quality.json](extraction-quality.json).

| Edition | Pages recorded | Pages with text | Pages with numeric superscript candidates | Pages flagged |
|---|---:|---:|---:|---:|
| English, 10 September 2026 | 402 | 402 | 152 | 0 |
| English–Kannada, 11 November 2025 | 799 | 795 | 542 | 403 |

The bilingual edition had 399 possible legacy-font pages and 4 image-only or sparse pages. The image-only or sparse signal identifies pages to review, including covers, and does not prove the entire PDF is scanned. Both editions recorded zero page extraction exceptions. Superscript counts are diagnostic and do not measure footnote recall. A page with no automatic flags can still have symbol encoding or reading-order issues.

The raw PDF, the original text stream and every extracted text span are retained. The spans preserve font, coordinates, flags and block/line positions, which can recover small markers and ordering in review. No note is matched to a provision by this pipeline. Point checks confirmed that the English text and small markers are present on English PDF page 42 and bilingual PDF page 79. Bilingual page 80 renders Kannada while its text layer is unsuitable for direct Kannada retrieval. English PDF pages 109 and 221 illustrate footer lines emitted out of visual order. See the [structure assessment](CONSTITUTION_STRUCTURE.md).

Rerun with `python -m backend.app.ingest seed` and `python -m backend.app.ingest report` from the repository root after installing backend dependencies.
