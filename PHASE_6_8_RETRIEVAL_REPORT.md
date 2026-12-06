# Phase 6.8 · Bilingual retrieval refinement

## Diagnosis and implementation

The Phase 6.1 baseline was replayed before changes with the installed XLM-R and BGE-M3 models and a read-only desktop database. In the education query, the inflected Kannada expression yielded no English search terms. BGE-M3 found the reviewed note at rank 78 and the old relevance gate rejected it. In the Lok Sabha query, two overlapping aliases produced the same English expansion and missed the women's reservation concept. Neither lexical nor dense retrieval included the expected note in its top 80. The original Unicode characters survived normalization and tokenization. Source eligibility and classifier guidance did not cause either failure.

Among the 17 earlier answerable hybrid abstentions, 16 had an expected item in at least one top-80 candidate list. The eligibility-verified items failed the relevance gate. One Kannada query had no expected item in either candidate list. The corpus contained the expected provision records, so these failures were distinguishable from statutory coverage gaps. The [baseline replay](data/evaluation/retrieval_phase68_failure_diagnostics.json) records original queries, ranks and rejection reasons.

| Component | Phase 6.1 | Phase 6.8 |
| --- | --- | --- |
| Query terms | Literal aliases | Deduplicated, inflection-aware query aliases and Kannada identifier spellings |
| Candidate retrieval | BM25 plus original BGE-M3 embedding | The original channels remain global. Kannada aliases provide an optional English semantic query with half-weight reciprocal rank fusion |
| Amendment lookup | Fixed topic routes plus explicit IDs | For education and Lok Sabha reservation, the source heading determines the provision. The existing reviewed mapping determines the amendment |
| Evidence support | Exact references, topic or heading support, or lexical and dense corroboration | Added a conservative agreement path for an Article ranked first by both original channels with a rare matching heading term |
| Missing statutory coverage | Existing intent markers | Broader wage phrasing. An incidental constitutional topic cannot supply evidence for a missing statutory answer |

No rule names the answer Article or amendment for the two reproduction cases. The reservation anchor requires both the reservation concept and the House of the People wording, so it does not treat the Legislative Assemblies as the Lok Sabha. The original query is retained in developer diagnostics. Query expansions are search aids, and the response preserves the source excerpt, verification status, PDF location, jurisdiction and hash. The BGE-M3 model, 2,381-chunk FAISS index, classifier and 0.35 threshold were reused. Model predictions remain a bounded ranking signal.

The [official English–Kannada Constitution](https://www.legislative.gov.in/static/uploads/2025/07/359f70a69695affb9d72f8393102bd2e.pdf) and the [Legislative Department glossary](https://www.legislative.gov.in/legal-glossary) were reviewed as possible authoritative terminology sources. The English search phrases correspond to verified indexed headings. The Kannada input variants are authored query aids pending native-language review. No Kannada evidence text or verified bilingual dictionary was inferred from the PDF's unreliable text extraction.

## Frozen comparison

The frozen file remains byte-for-byte unchanged. Routing rules were developed using existing development cases and a [separate 14-query bilingual development set](data/evaluation/retrieval_phase68_development.json) that covers the reported failures, spelling and digit variants, statutory gaps, ambiguous queries and unrelated queries. The frozen subset contains 32 queries per language. The selected Recall@1, @3, @5 and @10, MRR and nDCG@3 each equal the value in the corresponding row for this evaluation.

| Mode | English Phase 6.1 → 6.8 | Kannada Phase 6.1 → 6.8 | Selected Precision@3 EN / KN after |
| --- | ---: | ---: | ---: |
| BM25 | .6250 → .6250 | .5625 → .5625 | .2083 / .1875 |
| Semantic | .6250 → .6250 | .5625 → .5625 | .2083 / .1875 |
| Hybrid | .8750 → .9375 | .5625 → .5625 | .3125 / .1875 |
| Classifier-guided hybrid | .8750 → .9375 | .5625 → .5625 | .3125 / .1875 |

Raw frozen candidate Recall@10 remained .8125 English and .4688 Kannada for BM25, and .6250 English and .5313 Kannada for the original semantic channel. Hybrid recovered two additional English held-out queries. Incorrect abstention changed from 3/32 to 1/32 for English and stayed 14/32 for Kannada. One non-abstaining held-out result did not contain an expected item. Classifier guidance did not change the selected lists on this benchmark.

On the 16 controls expected to return no evidence, all four modes returned zero evidence selections. This measures the declared controls, not a general unsupported-evidence rate. Other passages outside the expected IDs are recorded separately as unjudged. These relevance labels and the Kannada phrasing still need independent legal and native-language review. The [complete evaluator output](data/evaluation/retrieval_phase68_results.json) records Recall@K, Precision@K, MRR, nDCG@K, raw candidate metrics, selected results, abstentions and control outcomes. Cached evaluation timing excludes embedding inference.

## Independent Phase 4 acquisition

The India Code transfer timed out. The original 29-page Gazette copy of the Code on Wages, 2019 was acquired from the [Gazette of India](https://egazette.gov.in/WriteReadData/2019/210356.pdf), parsed for PDF identity, and archived byte-for-byte. [Acquisition metadata](data/metadata/phase68-wage-acquisition.json) records its hash, official source and review state. The [Labour Ministry's catalogue](https://www.labour.gov.in/offerings/schemes-and-services/details/labour-codes-gzNzQzMtQWa) identifies a separate implementation document. Provision and commencement verification are outstanding. The archive was not ingested or added to the retrieval index.

Verified statutory and judgment coverage remains incomplete, including the employment and criminal probes. Most frozen Kannada misses have no usable lexical corroboration. Expanding the bilingual terminology resource requires an independently reviewed source-derived glossary and paired held-out evaluation. The official Kannada extract remains unavailable as indexed authoritative evidence.


## Live performance, integrity and release

The matched timing run alternated between the original desktop API on port 8000 and the refined API on port 8065. Each mode used the same seven development queries in each language. Median and nearest-rank p95 are HTTP round trips in milliseconds. With seven observations, p95 is the largest observed sample and is sensitive to machine load and warm-up.

| Mode | English baseline → refined median / p95 ms | Kannada baseline → refined median / p95 ms |
| --- | --- | --- |
| BM25 | 29.33 / 114.13 → 16.99 / 32.53 | 18.72 / 38.75 → 15.97 / 30.83 |
| Semantic | 245.00 / 1,675.30 → 174.60 / 235.34 | 263.64 / 392.00 → 213.68 / 407.54 |
| Hybrid | 238.59 / 302.98 → 206.35 / 230.63 | 245.58 / 301.65 → 230.56 / 497.69 |
| Guided hybrid | 349.42 / 871.63 → 258.33 / 332.78 | 348.95 / 426.13 → 262.71 / 522.86 |

Reformulation adds an embedding for matching Kannada queries. The higher refined Kannada hybrid tail is material even though the sample median improved. The refined server recorded a 4.45 GB peak working set and 5.32 GB private memory at sampling. The long-running desktop baseline process recorded 3.59 GB peak working set and 6.33 GB private memory at sampling. The earlier isolated Phase 6 measurement was 4.40 GB peak working set. Process lifetime and Windows working-set management differ, so these figures do not establish a causal RAM increase. See the [matched latency data](data/evaluation/retrieval_phase68_latency.json) and the [direct and proxy run](data/evaluation/retrieval_phase68_live.json).

All 60 backend tests passed with the configured classifier, including nine retrieval tests. The earlier pre-fix run failed the “salary was withheld” coverage test; the final run passed after recognizing that development phrasing. Frontend ESLint, TypeScript and production build passed. The original desktop SQLite database was opened read-only and returned integrity OK with zero foreign-key violations. The refined launcher started with all model and retrieval overrides cleared, detected both project-relative models and the unchanged index, and reported 2,381 chunks. A repeat launch reused both servers. A different index path was rejected and the running proxy remained ready. Direct and proxied guided results matched for all 14 probes, including evidence IDs, ranks and source metadata. The Scenario Analyzer still returned its original unavailable response.

Testing used the actual laptop and desktop database snapshot. The refined application ran from the writable checkout. The original desktop checkout stayed on Phase 6.1 for baseline comparisons and requires the bundle fast-forward for Phase 6.8. No model or vector files are included in Git.
