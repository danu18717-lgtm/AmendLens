# Bilingual generation resume, checkpoints 02 and 03

The original 438 records are identical to checkpoint 01. Checkpoint 02 adds 50 records across 25 bilingual groups. Checkpoint 03 adds 44 records across 22 bilingual groups. Each has its own Git commit, cumulative dataset, review export, distribution and SHA-256 manifest. Full generation remains incomplete.

| Category | Checkpoint 03 | Remaining planning count |
| --- | ---: | ---: |
| Single-domain | 344 | 776 |
| Two-domain | 110 | 370 |
| Three-domain | 32 | 168 |
| Four-domain | 0 | 40 |
| Out-of-scope | 24 | 76 |
| Clarification-required | 22 | 38 |
| Total | 532 | 1468 |

The 532 records comprise 266 English and 266 Kannada records and 154 scenario families. Motor Vehicles and Traffic Law has 58 positive record occurrences. The new groups include vehicle records and claims, wage calculations, education policy, privacy, family and property disputes, brief conversational Kannada and some code-mixed banking language. These are candidate examples. Independent bilingual and legal review remains pending.

Each cumulative run returned zero structural errors and zero exact or lexical near-duplicate flags. The manually recorded queue has 13 items, including family links and wording or overlap questions. These checks do not establish semantic distinctness. The records remain pending and unsplit. No four-label example was added simply to meet a quota.

The checkpoint script preserves prior record objects, refuses repeated group IDs and validates each cumulative checkpoint before publishing it. It writes per-batch and combined artifacts, updates the family crosswalk and review queue, and records the hashes. The checkpoint manifest pins the crosswalk and queue at its own Git commit, since these files continue to evolve.
