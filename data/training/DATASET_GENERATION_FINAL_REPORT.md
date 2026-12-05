# AmendLens final dataset generation report

The dataset reached 2,000 records in checkpoint 38. The run appended 528 candidate records across 264 bilingual groups in eight recoverable Git checkpoints. The original 1,472 records and their provenance are identical to the records at e57f64b. The corpus is unsplit, and all records are pending review. Taxonomy v0.2.0, the 14 IDs, canonical keys and legacy aliases are unchanged.

| Category | Records | Bilingual groups |
| --- | ---: | ---: |
| Single-domain | 1120 | 560 |
| Two-domain | 480 | 240 |
| Three-domain | 200 | 100 |
| Four-domain | 40 | 20 |
| Out-of-scope | 100 | 50 |
| Clarification-required | 60 | 30 |
| Total | 2000 | 1000 |

Language coverage is 1,000 English records and 1,000 Kannada records. The checkpoint lineage retains each incremental batch with independent cumulative validation, a distribution report and a SHA-256 manifest. The final export includes the 158 original taxonomy examples, the 200 refined pilot records, and 1,642 generated candidates from subsequent batches. All retain their source metadata.

Later batches used cumulative label counts to prioritize employment, education, property and aid examples and used short citizen questions alongside compound cases. Closely related variants were assigned to common families where identified. The whole corpus still needs review for distinctness, translation and labels. The planned per-domain single-label group count was 40. Actual counts are 41 for Constitutional and Fundamental Rights, 39 for Government Services and Administrative Law, and 40 for each other domain. No record was relabelled to equalize those values.

Model training and Phase 5 have not started.
