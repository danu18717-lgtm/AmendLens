# AmendLens · Phase 8.3 Legal Reference and Relationship Validation

Baseline `dedc574`. Both awareness formats use a read-only relationship lookup built with the verified SQLite corpus snapshot. The lookup admits only verified change rows attached to reviewed notes, verified archives, and stored constitutional units. It keeps the source edition, exact target, unit kind and parent, operation, Act title year, and recorded effective date. Conflicting records for the same edition, target and amendment are withheld. A reviewed row with no operation can support a generic relationship, without asserting a specific change.

Routing checks exact targets, including Article clauses, subclauses and Schedules. Parent, sibling and containing-structure relationships cannot satisfy an exact-target request. Bilingual explanations render insertion, substitution, modification, omission and repeal from the stored operation. They present the title year and footnote effective date as separate facts. Enactment, commencement and practical implementation require evidence for the stated event.

Historical-only notes have separate citation records and go through the same Phase 8.1 provenance gate. Reviewed removals suppress current-text delivery for the exact unit and known descendants when there is no clear later reviewed restoration. Historical notes remain navigable as history. This caught the legacy indexed chunk for Article 19(1)(f) without changing the retrieval index.

Explicit statutory section lookups require the exact section in a verified current edition. An ambiguous section number prompts for an Act. A named Act must match a stored title. A constitutional-to-statutory question preserves independently supported material and reports the missing relationship. The local schema has no reviewed edge joining these document types. Co-retrieval and reference-only links supply no such evidence.

## Verification

Both awareness formats passed direct checks against the real SQLite records for Article 21A and the 86th Amendment, Articles 330A and 334A and the 106th Amendment, and suppression of current wording for Article 19(1)(f). The snapshot contained 60 usable reviewed records, including five outside the retrieval corpus, and identified two inactive unit keys. The installed corpus still has 2,381 chunks and fingerprint `c0f93a370040d26c9f9b98552c0f5b0db6b8888a559bb0869cc629504198ff5f`.

- **177 essential backend tests passed** in 26.57 seconds. Focused tests include wrong but existing amendment numbers, mismatched operations, historical scope, parent and sibling targets, bilingual Schedule and statute lookups, wrong date roles, conflicting mappings and reference-only links.
- **24/24 frozen bilingual cases retained their required evidence and provider-disabled routing outcomes.** The eight existing offline mock-generation cases took the Phase 8.2 fallback. The fixture digest remained `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`. External provider calls were zero.
- Relationship selection and claim checks measured **0.16 ms median and 0.20 ms p95** in the four frozen structured cases that exercised those checks, below the 1 ms median and 3 ms p95 targets. Across all 24 cases the replay reported 0.00 ms median and 0.19 ms p95. The four-case p95 is the maximum observed value using nearest rank.
- The one-time relationship snapshot stage took **1.72 ms**. It includes the SQLite note query, existing note materialization, relationship grouping and inactive-unit detection. The request path uses the loaded snapshot.

## Remaining limitations

The lookup reflects the reviewed edition and available records. It cannot resolve unreviewed relationships, establish events outside that edition, or verify practical implementation from the effective date alone. Statutory name matching is conservative and may need a full stored title or clarification. The existing API contracts and navy-and-gold UI remain in place. The delivery target remains an installable Capacitor Android APK backed by FastAPI over HTTPS.
