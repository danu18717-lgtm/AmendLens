# AmendLens · Phase 8.1 Citation Validation Architecture

Baseline `e8fc9f8`. Both awareness endpoints now release answers through one provider-independent validator. The structured API remains at schema version 1.0. The Scenario Analyzer, frontend and source navigation are unchanged.

## Delivery checks

- The validator resolves every published citation against a read-only ID index of the loaded verified corpus. It compares the published card and the answer's selected row with the stored record, including provision, amendment number, effective date, document identity, edition, hash, URL, excerpt and PDF page range. Act title years come from the stored reviewed note heading or archived Act title.
- Deterministic claims may cite only the selected answer context. Generated claims must also cite an exact excerpt from the actual generation packet. The gate checks supported citation labels, identifier lists, years, dates and PDF pages in prose, and checks the structured claim and source links. The existing quotation, qualification and unsupported-claim guards still apply to generated text.
- Official reference links remain separately labeled navigation. A reference-only record cannot satisfy a support check. The internal outcomes are **valid** for consistent verified support, **partially valid** when an answer contains trusted records and a citation defect, **invalid** when validation fails without usable support, and **unverifiable** for consistent responses with no supporting citations.
- Any citation defect replaces the answer with a localized insufficient-evidence response without claims or source cards from the rejected answer. Legitimate clarification, outside-scope and insufficient-evidence responses preserve their existing behavior and separate reference links. Outcome codes and timings are internal.

## Verification

All 115 essential backend tests passed in 5.45 seconds. Focused regressions cover both delivery formats, English and Kannada, fabricated and reference-only IDs, missing metadata, corpus and generation-packet membership, mismatched articles and amendments, Act years, effective dates, PDF pages, URL and hash mismatches, unsupported remedy claims, and corrupted projections.

All 24 frozen cases matched expected outcomes, 12 in each language. Every required evidence ID survived mock legacy, provider-disabled legacy and provider-disabled structured delivery. The run used the installed 2,381-chunk corpus and verified fixture SHA-256 `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`. The generation path used only the in-process fixture. No external calls, downloads, retraining or index rebuild were needed.

The structured delivery validator measured **0.62 ms median and 6.16 ms p95** across the 24-case Windows replay. The timer isolates validation after answer projection and excludes the one-time lazy corpus ID index build. It measures local processing without HTTP or Android rendering.

## Limitations

Structural validity establishes citation provenance and scoped metadata agreement. It does not establish semantic entailment, guarantee a translation, verify current implementation, or decide how a provision applies to an individual case. Recognizers cover explicit identifier, calendar-date and page formats used by the supported outputs. Free-form descriptions and implicit assertions still need later review. Coverage still depends on the stored verified corpus.

The product remains an installable Capacitor Android APK backed by FastAPI over HTTPS. No packaging was performed in this phase.
