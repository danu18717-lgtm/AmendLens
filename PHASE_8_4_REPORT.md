# AmendLens · Phase 8.4 Hallucination Detection and Safe Fallback

Baseline `249b791`. Both awareness endpoints retain the Phase 8.1 citation, Phase 8.2 claim and Phase 8.3 relationship gates.

## Implementation

- Provider envelopes with invalid shape, duplicate keys or inconsistent language or status are rejected in full. Well-formed envelopes use the existing grounding and claim checks per claim. Failed claims are dropped. A surviving claim must retain its required related qualification. When a separately indexed qualification applies, the response can show the official wording and qualification instead of a simplified explanation.
- Incoming evidence is checked against the in-memory verified snapshot. Conflicting current wording is withheld for the affected provision and its dependent explanation. Reviewed historical notes remain a separate source category. Independently verified provisions can still be delivered.
- Both formats build citizen-facing content from accepted claims, verified source metadata, and fixed bilingual copy. Registry entries must match both official reference title and URL. Raw retrieval diagnostics and suggested question text are excluded. The final structured check covers the published claim content, headings, references, coverage, clarification and disclaimer. A damaged projection is rebuilt from accepted content and checked again. If the rebuild fails, delivery uses a minimal localized abstention.
- Existing statuses distinguish insufficient evidence, clarification, unsupported scope, unrelated questions, retrieval failure and provider fallback. The conflict notice identifies the part withheld without exposing internal reasons. Advice claims, guarantees and invented remedies cannot survive these checks merely by citing a valid record.

## Verification

- **229 essential backend tests passed** in 11.50 seconds, with no failures or skips on the final run. The tests cover bilingual fabrication attempts, criminal and employment advice, outcome guarantees, misleading reservation claims, lost provisos, mixed recovery, contradictory current wording, malformed mock output, and projection tampering. Endpoint tests check the serialized JSON for both routes.
- An interim run found eight failures involving mock fixture IDs, fallback notices hidden by a comparison summary, and qualification handling in a legacy test path. Those cases passed in the final run.
- **24/24 unchanged frozen bilingual cases** retained every required evidence ID and their expected provider-disabled routing outcomes. The evaluator used the installed classifier and 2,381-chunk index. The corpus fingerprint remained `c0f93a370040d26c9f9b98552c0f5b0db6b8888a559bb0869cc629504198ff5f`. External provider calls were zero. No new request-time database or network calls were added.

## Performance

| Desktop sample | Cases | Median | p95 |
| --- | ---: | ---: | ---: |
| Normal structured delivery, frozen replay | 24 | 0.02 ms | 0.05 ms |
| Legacy mixed-claim recovery, in-process bilingual mock | 60 | 0.14 ms | 0.19 ms |
| Structured mixed-claim recovery, in-process bilingual mock | 60 | 0.14 ms | 0.20 ms |

The timer covers incoming evidence and reference screening, conflict handling, the additional structured publication checks, and mixed-claim recovery where exercised. It excludes retrieval, inference, HTTP transport and the pre-existing validation stages. Both measured paths were below the 1 ms median and 3 ms p95 targets.

## Remaining limitations

The verifier covers reviewed sources and supported wording patterns. It may withhold unfamiliar paraphrases, and it can isolate conflicts only among the current records available to an answer. It does not adjudicate case facts or predict outcomes. The API contracts and navy-and-gold UI remain in place. The delivery target remains an installable Capacitor Android APK backed by FastAPI over HTTPS.
