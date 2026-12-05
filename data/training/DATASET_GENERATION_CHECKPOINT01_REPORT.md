# Dataset generation checkpoint 01

This is a partial checkpoint for the approved 2,000-record generation task. It contains the 358 existing records and 80 new candidate records, with 219 records per language. The new candidates were composed as 40 bilingual groups with paired facts and independently specified labels. The base records were compared for exact object equality after concatenation. The taxonomy, earlier exports, and earlier reports remain unchanged.

| Category | Combined checkpoint records | Remaining to planning target |
| --- | ---: | ---: |
| Single-domain | 286 | 834 |
| Two-domain | 90 | 390 |
| Three-domain | 28 | 172 |
| Four-domain | 0 | 40 |
| Out-of-scope | 18 | 82 |
| Clarification-required | 16 | 44 |
| Total | 438 | 1562 |

The first checkpoint is smaller than the planned batch size of about 100 bilingual groups. It emphasizes traffic law, public-record disputes and related hard negatives. No four-domain example was forced into this batch. The current 438 records are unsplit. New candidates and their family assignments remain pending review.

For the final split, build one feature vector per scenario family using its counts for the 14 supervised positive labels, scenario categories, language, and total rows. Reserve rare-label families first, then assign whole remaining families to minimize deviation from target split distributions. Rebalance by swapping entire families. Audit rare labels and category representation, and validate family exclusivity before any training export. The current deterministic family hash helper guarantees exclusivity. It does not perform multilabel stratification.
