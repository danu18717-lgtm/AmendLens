# AmendLens bilingual pilot generation report

This is the first review batch for the 2,000-record target. The pilot file contains 100 new bilingual groups and 200 new records. The 79 existing bilingual taxonomy seed groups are deliberately kept separate so reviewers can distinguish new material from the existing annotations.

| Category | Existing records | Pilot records | Remaining after seed and pilot | Final target |
| --- | ---: | ---: | ---: | ---: |
| Single-domain | 140 | 112 | 868 | 1120 |
| Two-domain | 12 | 48 | 420 | 480 |
| Three-domain | 0 | 20 | 180 | 200 |
| Four-domain | 0 | 4 | 36 | 40 |
| Out-of-scope | 2 | 10 | 88 | 100 |
| Clarification-required | 4 | 6 | 50 | 60 |
| Total | 158 | 200 | 1642 | 2000 |

The pilot has 100 English and 100 Kannada records. Each domain has four new single-domain groups and five original seed groups, leaving 31 single-domain groups per domain. The pilot contains short questions and longer scenarios involving villages, cities, schools, farms, workplaces, shops, banks, families, older relatives and public offices. Multi-domain cases state separate issues or requests for each proposed label. These records describe fictional situations and include no statutory citations, invented legal holdings or determinations of entitlement.

Each row has its own language-specific scenario ID. Its English and Kannada versions share a group ID and family ID. Related variants share a family where identified. See the quality report for links to existing seed examples and groups that still need human review. Rationale is shared annotation metadata in English. Clarification questions are supplied in the record language.

Records use ordered numeric IDs. The unchanged v0.2.0 taxonomy provides names, keys and the two legacy aliases. Known out-of-scope examples carry a zero vector with a full supervision mask. Clarification-required examples have null labels, vector and mask and a localized question. All 200 pilot records are pending review. No split, training export, model training or further batch was produced.

## Reproduce validation

From the repository root:

```powershell
python data/training/dataset_validation.py data/training/amendlens_dataset_pilot_v0.2.0.json --distribution data/training/dataset_distribution.json --pilot
```

The distribution report counts labels across language records, so one bilingual positive contributes two label occurrences. For multi-label scenarios, each supported label contributes independently.
