# AmendLens final dataset quality report

## Release status

The 2,000-record dataset is complete as a candidate corpus. All records remain pending review and neither final export contains split assignments. Legal, linguistic and semantic adjudication are incomplete. The output is available for dataset review and Colab import. No independent human or expert approval is claimed.

## Structure, labels and provenance

The cumulative validator found zero structural errors, zero exact normalized duplicate pairs and zero lexical near-duplicate flags at the standard 0.70 character four-gram Dice threshold. All 1,000 groups have an English and a Kannada record with matching annotation metadata. Taxonomy v0.2.0 and its original 14 label assignments and legacy aliases match the baseline. The 1,472 original records matched checkpoint 30 exactly. Provenance counts are in dataset_audit_final.json.

All 100 out-of-scope records have an all-zero 14-position vector and a complete mask. All 60 clarification-required records have null labels, vectors and masks and retain a clarification question in the record language. The dataset distribution records total positives and single-domain coverage for all IDs. Positive occurrences range from 184 for Constitutional and Fundamental Rights to 232 for Cybercrime and Digital Privacy. Multi-label occurrences are counted separately for each language row.

## Semantic duplication, family leakage and bilingual review

The family crosswalk covers all 1,000 groups in 293 families. There are 102 families with multiple groups. The largest family has 34 groups. A deterministic family-split dry run found no family crossing partitions. The dry run was kept in memory and did not create a training split. Related cases within a family can still be redundant, and missed relations across families could leak. Larger families should be reviewed before any stratified split.

A second same-language screen across family boundaries at the more sensitive 0.55 Dice threshold identified five record pairs across four group pairs. The candidates were added to the consolidated review queue as semantic review leads. This is a lexical heuristic. Family assignments and manual spot checks expose additional overlap invisible to the lexical score. Full semantic adjudication remains pending.

Paired metadata, required scripts and special records were validated across both languages. Literal numeral matching and word-count ratio heuristics found zero flags. Those checks cannot certify semantic equivalence. The Kannada includes conversational questions and some code-mixed terms. Register, idiom, omissions and legal nuance require independent bilingual review.

## Queue and reproducibility

All 86 original annotation-queue items were checked for pending status, a reason and valid scenario group references. The consolidated queue retains those entries and adds four cross-family candidates for a total of 90. The original queue contains 35 family overlap items, 28 label-boundary items including one typed boundary, 22 language or translation items, and one quality-review item. No decision was automatically accepted or closed. Proposed corrections are recorded separately.

Checkpoint 38 hashes verified. The release manifest records hashes of the released dataset, Colab export, audit, distributions, crosswalk, queue, documentation and taxonomy. All three targeted dataset refinement tests passed. The full export remains pending review and requires authorization before model training or Phase 5.
