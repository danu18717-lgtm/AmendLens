# Phase 3.1 constitutional review

| Index measure | Phase 3 | Phase 3.1 |
|---|---:|---:|
| Articles | 502 | 502 |
| Clauses | 876 | 876 |
| Subclauses | 541 | 745 |
| Detected footnote blocks | 704 | 704 |
| Explicit amendment references | 480 | 480 |
| Distinct numbers in explicit references | 101 | 101 |
| Manually scoped, public amendment numbers | 11 | 21 |
| Verified links | 24 | 57 |
| Reviewed footnotes | 21 | 49 |
| Unresolved under the legacy extractor's criterion | 40 | 32 |

The current dashboard classifies the 704 notes into 49 manually reviewed, 284 high-confidence automated, 363 requiring manual review, and 8 unresolved with no same-page body target. The high-confidence and manual-review classes together contain 647 pending notes. The legacy metric also marks competing targets unresolved, so it differs from the narrower dashboard category. Zero automatically validated links are published.

Visual spot checks expanded the pinned review manifest for Articles 15, 16, 45, 51A, 80, 82, 83 and 84, Part IVA, several Schedules, and emergency and amendment procedure provisions. Page 67 marker 3 and page 247 marker 1 were visually confirmed at both indexed targets. Page 183 recognizes a numbered note without a period. On page 291 the Schedule table rule and footer separator are distinguished spatially. On page 260 the marker following the ratification language applies to the continuing proviso of Article 368(2). The prior automatic candidate attached it to subparagraph (e). Omitted Article 31 remains an inline annotation and does not acquire an unrelated footer reference.

## Evaluation

The [reference set](../evaluation/phase31-reference.json) contains 28 visually adjudicated cases, including three that expect the system to abstain. It identifies 29 expected target pairs. Predictions are only pairs the automated rule labels high confidence. Correct pairs must match exact provision keys. Precision is correct predictions divided by predicted pairs. Recall is correct predictions divided by expected pairs. Coverage is the share of all 28 cases with a prediction.

| Advisory rule | Correct | Incorrect | Missed expected pairs | Precision | Recall | Case coverage |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 18 | 1 | 11 | 94.7% | 62.1% | 67.9% |
| Revised | 18 | 0 | 11 | 100% | 62.1% | 64.3% |

The revised rule abstains when a candidate starts on an earlier page. The case set guided that change, so this is a development-set comparison. It has no independent reviewer and gives no corpus-wide accuracy guarantee. Batch approval and automatic promotion remain unavailable. Use a separately adjudicated holdout before enabling either. Reproduce with `python -m backend.app.evaluate_reviews`.

## Reviewer workflow

Run the FastAPI server locally with AMENDLENS_REVIEW_TOKEN in its environment, using a private token of at least 24 characters. AMENDLENS_REVIEWER sets the audit identity for that local server. Open `http://localhost:8000/review`, enter the token, filter the queue, select a note, and compare the highlighted positions and exact footer with the official PDF link. The citizen frontend contains no admin navigation. The token lives only in the page's memory.

Approve adds a single extracted amendment-to-candidate link. Correct may target an alternate indexed Article, clause, Part or Schedule and replaces the links for the selected amendment on that note. Reject and unresolved withdraw the note's public links. Each action takes a rationale and records reviewer, timestamp, edition page anchor and exact footer digest. A stale action fails. Compatible audit decisions replay on rebuild. When the source wording changes, compare it again before reapproving.

## Future bilingual retrieval

Keep retrieval identifiers bilingual-input agnostic. A future Kannada query can use cross-lingual retrieval against verified English chunks keyed by edition SHA-256, provision path, page, original text and verified amendment evidence. A Kannada explanation should carry a generated-language label and retain the original English citation. The official Kannada PDF remains separately linked for direct reference. The legacy layer is excluded from searchable legal wording. This phase adds no embeddings, RAG or generation.
