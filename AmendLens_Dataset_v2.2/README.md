# AmendLens scenario dataset v2.2 (Corrected Development Split)

- **Base**: Derived strictly from `AmendLens_Dataset_v2.1/development.jsonl` (`700` records, `70` scenario families). `AmendLens_Dataset_v2.1/` is preserved untouched. Validation and test splits were not accessed.
- **Verification Discipline**: Corrected replies resolve confirmed audit defects (meta-note leak in `008`, secular vs personal law errors in `049-052`, role/context contradictions in `conversation` turns, Kannada mistranslations in `023/042/066/075/091/099` and MT cleanups, certificate retention in `046/074`, missing authority escalation in `093/097`), but remain marked `legal_evidence_status: "pending_verification"` (`legally_verified_replies: 0`) pending official statutory indexing and human legal review.
- **Language Policy (Decision 2)**: Kanglish (`kn-Latn`) inputs default to Kannada-script replies (`reply_language: "kn"`); per-record `expected_behaviour` has been aligned accordingly.
- **Audit Trail**: Every modified field is recorded in `correction_ledger.jsonl` with `query_id`, `scenario_id`, `field`, `original_value`, `corrected_value`, `reason`, and `verification_status`.
