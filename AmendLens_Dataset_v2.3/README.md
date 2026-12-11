# AmendLens scenario dataset v2.3 (Evidence-Grounded Development Split)

- **Base**: Derived strictly from `AmendLens_Dataset_v2.2/development.jsonl` (`700` records, `70` families). `v2.1` and `v2.2` remain untouched; validation and test splits were not accessed.
- **Grounding**: Every record includes `grounding` (`verified_evidence_ids`, `supported_claims`, `unsupported_claims`, `required_qualifications`, `practical_remedies`, `appropriate_authorities`, `clarification_needed`, `jurisdiction`, `independently_legally_reviewed: false`) mapped against the `2,528`-chunk verified SQLite corpus.
- **Verification Honesty**: `independently_legally_reviewed: 0`. No synthetic reply is marked as independently legally verified.
