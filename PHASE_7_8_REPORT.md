# AmendLens · Phase 7.8 acceptance

Phase 7.8 passed desktop acceptance. Implementation commit `cdddccafb9235a5f936f81d472f10a3ad52b240b` builds on the recovered checkpoint `e239fe7`. The launcher checks backend compatibility using the structured API version and a fingerprint of its implementation and settings. The dependency probe now passes ordinary module names as PowerShell arguments and passed a fresh launch through the permanent Windows launcher. Identical in-flight requests share classification and retrieval. Structured responses reuse parsed query metadata and skip legacy formatting.

## Controlled desktop performance

Windows desktop, local XLM-R and BGE-M3, 2,381 evidence chunks, providers disabled. Each route received the same six English and Kannada prompts three times after startup. Each run also sent three bursts of six simultaneous identical 86th Amendment requests through Vite.

| Measurement | Main baseline `c6122ab` | Phase 7.8 |
| --- | ---: | ---: |
| Fresh launcher startup to readiness, one launch | 100.35 s | 70.24 s |
| Direct FastAPI latency, median / p95, 18 requests | 612 / 896 ms | 589 / 853 ms |
| Vite proxy latency, median / p95, 18 requests | 582 / 839 ms | 570 / 808 ms |
| Concurrent requests with verified results | 3/18 | 18/18 |
| FastAPI working set after load / lifetime peak | 2.54 / 3.42 GiB | 3.19 / 3.24 GiB |
| Vite working set after load / lifetime peak | 81.4 / 97.6 MiB | 79.6 / 97.0 MiB |

Recovered duplicate bursts had median latency of 674–708 ms and p95 of 683–720 ms. The prior recovery smoke test measured a 128 ms sequential average with a separate workload. These are small local samples. Desktop load and OS caches can affect the timings and memory, and the recovered backend's working set was higher at the post-load snapshot. Concurrent distinct queries still depend on process-local admission controls.

## Browser smoke

One instrumented Vite development navigation reached first contentful paint in 656 ms, mounted the Home composer in 5,504 ms and reached the second animation frame after mount in 5,826 ms. From submit to answer DOM / second frame, the English Article 14 sample took 594 / 611 ms and the Kannada Article 21 sample took 262 / 269 ms. The expanded English card displayed the indexed quotation and its official PDF link. Kannada chat rendered in dark mobile preview and the outer page showed no horizontal overflow. These browser timings include request time and development tooling. Android WebView and release rendering remain unmeasured.

## Safety, privacy and failure handling

- Live requests with malformed JSON, multipart input and over 4,000 characters were rejected. A 4,000-character request was accepted. The multipart fixture was neither echoed nor logged. The chat attachment control keeps the selected filename in the tab and the API client sends only text and language.
- The tested instruction-override prompt with an invisible Unicode character did not introduce its invented Article. Unsupported assault and unpaid wages fixtures returned evidence gaps without statutory sources, citations or remedies. Synthetic request-body and query markers were absent from the inspected launcher logs.
- Recovery tests verify that a timed-out duplicate waiter leaves the shared job running, that completed results are not cached, and that distinct text, language or classifier configurations do not share a result. The recovered launcher passed outdated-instance rejection and compatible-instance reuse.

## Frozen evaluation and automated checks

The unchanged 24-case Phase 7.1 fixture replay matched 24/24 expected outcomes, 12 per language, with required evidence preserved. The local harness verified fixture SHA-256 `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`. The replay used the installed classifier and index, with mock generation only and zero external provider calls. Total harness latency was 728 ms median and 1,240 ms p95 with 3.96 GiB peak process memory.

The recovered checkout had already passed 127/127 backend tests across runs, including four focused Phase 7.8 tests, plus ESLint, TypeScript and the production build. This acceptance pass verified the launcher change and ran the live probes, browser smoke and frozen replay.

## Remaining requirements

Production deployment requires HTTPS, restricted CORS, ingress request-size and timeout limits, durable rate limits and quotas shared across workers, and redacted logs with controlled access and retention. Live provider enablement also requires durable spending enforcement and provider-account limits. Existing counters are process-local. Providers remain disabled.

Statutory evidence coverage remains incomplete. Official Kannada text indexing and independent legal and Kannada review remain open. Full claim-level citation validation belongs to Phase 8. The delivery target remains an installable Capacitor Android APK backed by FastAPI over HTTPS.
