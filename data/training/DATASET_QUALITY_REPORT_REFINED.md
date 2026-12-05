# Refined pilot quality report

The refinement contains the same 100 pilot group IDs and 200 records, evenly split between English and Kannada. The original pilot, original quality report and taxonomy remain available unchanged. The combined Colab review export contains 358 records across 179 groups, including the 158 accessible taxonomy seed records. All records remain pending review. No private Colab notebook or separate seed file was available for an end-to-end check. Import compatibility was verified with representative flat Colab records and the embedded seeds.

| Category | Refined pilot records | Remaining after seeds and refined pilot |
| --- | ---: | ---: |
| Single-domain | 112 | 868 |
| Two-domain | 50 | 418 |
| Three-domain | 22 | 178 |
| Four-domain | 0 | 40 |
| Out-of-scope | 10 | 88 |
| Clarification-required | 6 | 50 |
| Total | 200 | 1642 |

Each domain retains four pilot single-domain groups. Motor Vehicles and Traffic Law has six positive pilot groups, including two multi-domain groups. It remains the least represented domain by pilot label occurrences. Review balance in the next batch using counts of distinct families and scenario types, with realistic connected vehicle-related cases.

## Family assignment and language review

The crosswalk covers all 179 groups across 113 families. It links pilot-035 and pilot-036 to the academic-recognition seed. Other shared families include child adoption, public speech, land boundaries, unauthorised digital access, app disclosure, phishing and bank disputes, registration transfers and motor accident compensation. These assignments are conservative review proposals. The importer honors the crosswalk when normalizing known groups. The splitter hashes each family once and sends every member to one partition. The validator checks declared family consistency, and the split audit rejects a family crossing partitions. No split was assigned to the delivered dataset.

Revisions were made to nine Kannada-only pairs and three bilingual pairs. Example changes include colloquial wording in pilot-099, preserving the examination distinction in unchanged pairs, retaining the distinction between registering a complaint and asking for official review, and keeping the credit-recognition fact explicit in pilot-035. For later batches, sample formal written Kannada, conversational Kannada, natural Kannada-English code-mixing and short citizen questions across legal topics. Have bilingual reviewers check actors, chronology, factual qualifiers, remedies and scope before promoting records. This was a drafting review. Independent Kannada and legal approval remain pending.

## Import and Colab contract

The importer accepts flat UTF-8 JSON arrays and JSON Lines. Supply a shared group ID using group_id or scenario_group_id, text or scenario_text, language or lang, and labels, label_ids or expected_label_ids. Labels can be integer IDs, canonical keys or accepted aliases for IDs 10 and 12. Groups with imported IDs keep a stable normalized identifier, and scenario IDs are derived from group and language. Imported seed files can use the seed source namespace. Supply a crosswalk for additional known families. The embedded seed option reads the unchanged taxonomy.

The export uses numeric labels for audit and label_vector for the classifier's 14 binary targets. Consume supervision_mask when adapting loss for partially reviewed examples. An unmasked zero is a confirmed negative and a masked zero is a placeholder. Known positives must be supervised. Out-of-scope rows have an all-zero target and a full mask. Clarification-required rows have null labels, targets and masks. Hold them outside supervised export. An in-scope row can have up to 14 supported labels. Five or more use the five-plus-domain reporting category.

Reproduce the combined review export from the repository root:

```powershell
python data/training/dataset_importer.py --include-taxonomy-seeds data/training/amendlens_dataset_pilot_refined_v0.2.0.json --output data/training/amendlens_colab_export_v0.2.0.json
```

Validate the refined pilot:

```powershell
python data/training/dataset_validation.py data/training/amendlens_dataset_pilot_refined_v0.2.0.json --crosswalk data/training/scenario_family_crosswalk.json --distribution data/training/dataset_distribution_refined.json
```

The refined pilot validation reported zero structural errors, zero exact normalized duplicates and zero lexical near-duplicate flags at the existing threshold. The family crosswalk and manual review cover semantic variants the lexical test can miss. The 1,642 remaining records are gated on review. Training and Phase 5 have not started.
