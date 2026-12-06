# Phase 7.3 · Intelligent query routing and token optimization

Phase 7.3 builds on desktop-verified commit `d038a9c1836ff48c280413ca4db23aa27c88a689`. The change is server-side and preserves the existing awareness request and status contract. The response adds `official_references`, whose entries carry `reference_only`. The Scenario Analyzer continues to use its existing API. The Android deliverable remains an installable Capacitor APK that connects to the deployed FastAPI backend over HTTPS.

## Routing and evidence

- Requests with explicit Article or amendment numbers resolve against the verified corpus, even when the ranked top five omit a target. Comparisons show indexed passages for each supported target. Missing targets produce a partial or insufficient result. Bare, ambiguous or excessively broad references request clarification.
- Historical answers use reviewed relationships or archived original Act sections, cite the PDF page and distinguish the year in an Act title from the effective date recorded in a footnote. Requests about application dates surface the missing verification of practical implementation. Amendment history is limited to the reviewed subset.
- Recognized statutory gaps take precedence over generation. Assault, unpaid wages and recognized unsupported family, consumer and cyber issues get a coverage gap. If the request also asks for an indexed Article, the Article can be shown separately as partial evidence. The archived Code on Wages remains unapproved.
- The XLM-R classifier provides supporting metadata and a small retrieval ranking boost. The threshold is 0.35 and the taxonomy is 0.2.0. The BGE-M3 embeddings, BM25, FAISS, 2,381 evidence chunks, Kannada retrieval improvements and Windows launcher are preserved. No retraining, model downloads or index rebuilds occurred.

## English and Kannada examples

Both of these prompts ask which amendment introduced Article 21A. The answer quotes the reviewed English footnote and the API supplies its official URL, page and source hash.

- **English** — “Reviewed relationship between Article 21A and Amendment 86 (2002). Effective date recorded in the footnote 2010-04-01.”
- **Kannada** — “ಅನುಚ್ಛೇದ 21A ಮತ್ತು ತಿದ್ದುಪಡಿ 86 (2002) ನಡುವಿನ ಪರಿಶೀಲಿತ ಸಂಬಂಧ. ಅಡಿಟಿಪ್ಪಣಿಯಲ್ಲಿ ದಾಖಲಾದ ಜಾರಿಗೆ ಬಂದ ದಿನಾಂಕ 2010-04-01.”

Verified footnote, PDF page 42, `amendment-note:1:42:2:86:21A`:

> 2.  Ins. by the Constitution (Eighty-sixth Amendment) Act, 2002, s. 2 (w.e.f. 1-4-2010).

The Kannada interface labels the quote as official English source wording. The Act title year and footnote date are separate pieces of evidence. A conclusion about implementation in practice requires additional sources.

## Token and privacy controls

Only bounded single-Article explanations can take the provider path. Text lookups, comparisons, historical relationships, identified gaps, personalized action requests and recognized prompt-injection phrasing bypass it. Model packets include only the requested output language and verified constitutional units with their IDs and source language. The backend selects the identified Article family, retains its complete units and detached qualifications, and collapses a provision into its enclosing unit only when the original wording is contained verbatim within the same source and page range. A packet that exceeds the input budget falls back to indexed evidence without trimming a proviso. The output cap is sent to the adapter and reported input and output are checked against the limits.

Input estimation uses the UTF-8 byte sizes of the packet, schema and instructions with adapter-specific framing allowances. These are planning proxies rather than calibrated counts for a particular model. Retries remain limited to eligible HTTP 429 responses with a numeric delay, a shared deadline and a new quota reservation for each attempt. Identical authorized provider packets share one in-flight attempt sequence per worker. The digest keys exclude raw requests and user identifiers. The worker discards the task after completion so no completed response cache or persisted user text is introduced. Coalescing does not skip local retrieval. Only the originating request reports billed usage if a provider returns it.

External providers are disabled by default. Credentials and authorization remain server-side. Excerpt-only reasoning can explain source wording. It cannot reliably identify which factual detail a citizen wants addressed or decide how the law applies to their situation. A later pilot could extract and validate a small closed set of nonidentifying issue and question categories locally, keep facts and uploads on the trusted server, and compare controlled intent selectors against an excerpt-only baseline. Any external payload expansion needs separate approval, data minimization, an assessment of reidentification risk, and independent Kannada and legal review. Public or multi-worker paid service requires durable shared reservations and rate limits, provider spend controls, and reconciliation of measured use. The current per-worker UTC-day quota resets on restart.

## Matched offline evaluation

The matched run replayed the 24 frozen Phase 7.1 prompts and 16 separately written bilingual Phase 7.3 regression prompts. It passed the same live local retrieval result to the exact Phase 7.2 Git implementation and Phase 7.3. Both used providers disabled, with zero external model calls and zero measured provider tokens. Each prompt ran once after warm-up in a single process with the installed XLM-R classifier and BGE-M3/FAISS index. The Phase 7.1 manifest checksum matched `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`. The corpus fingerprint remained `c0f93a370040d26c9f9b98552c0f5b0db6b8888a559bb0869cc629504198ff5f`.

| Measure | Phase 7.2 | Phase 7.3 |
| --- | ---: | ---: |
| Correct routes, all | 29/40 (72.5%) | 40/40 (100%) |
| Correct routes, frozen Phase 7.1 | 24/24 | 24/24 |
| Correct routes, new regression set | 5/16 | 16/16 |
| Correct routes, English | 15/20 | 20/20 |
| Correct routes, Kannada | 14/20 | 20/20 |
| Unnecessary explanation candidates | 5/30 (16.7%) | 0/30 |
| Incorrect explanation bypasses | 0/10 | 0/10 |
| Cases preserving every required evidence ID | 27/28 | 28/28 |
| Deterministic answer citation and record checks | 0/18 | 18/18 |
| Estimated input across explanation candidates | 21,067 | 14,456 |

Unnecessary candidates count eligible explanation routes among the 30 expected deterministic prompts. Incorrect bypasses count expected explanation routes where the router selects a deterministic intent. Actual provider availability is a separate gate. All ten Phase 7.3 explanation cases reached provider-disabled fallback. The deterministic check requires the expected route, all required citation IDs in the answer and all returned excerpts and hashes to match the indexed records. The 18-case check covers grounded deterministic responses, with nine prompts per language. It checks traceability and fidelity to the indexed record. It does not score legal completeness or Kannada prose quality.

The comparable byte-based input proxy fell by 6,611 units (31.4%) across the 40 prompts. Bypassing five unnecessary packets saved 7,603 estimated units. Sending additional Article 18 context for the two clause explanations added 992 units. The 24 frozen prompts had identical totals of 10,880 estimated units. The duplicate and proviso test exercises compression separately. It checks that a contained copy is dropped and a detached proviso survives. With the default 500-token output cap and one attempt, the potential output cap across candidates fell from 7,500 to 5,000 tokens. These estimates describe hypothetical provider traffic. No actual provider consumption, cost or savings were measured.

| In-process latency, median / p95 | Phase 7.2 | Phase 7.3 |
| --- | ---: | ---: |
| All, retrieval plus awareness | 219.61 / 390.00 ms | 220.81 / 390.29 ms |
| English, retrieval plus awareness | 211.50 / 326.66 ms | 213.29 / 327.05 ms |
| Kannada, retrieval plus awareness | 235.25 / 425.56 ms | 236.36 / 427.01 ms |
| Awareness stage only | 0.08 / 0.17 ms | 0.71 / 2.18 ms |

The shared benchmark process peaked at 4,836,917,248 bytes (4.50 GiB) working set, including both models. The run reused one retrieval pass per prompt to isolate routing changes. It does not measure HTTP, provider latency, concurrent load, or a per-version memory delta.

To reproduce on the accepted desktop installation:

```powershell
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path 'artifacts/models/BAAI-bge-m3-phase6').Path
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m backend.awareness_phase73 --output .pytest_cache/awareness-phase73.json
```

The first full test run exposed that an upstream `no_relevant_evidence` response could be relabeled when the request contained an explicit Article. The compatibility rule now preserves the upstream result when the corpus provides neither eligible evidence nor a recognized statutory gap.

## Verification

- **Backend** — All 89 configured-model tests passed. The new tests cover missing comparison targets, ambiguous references, simultaneous statutory gaps, injection phrasing, reference-only links, in-flight duplicates, preservation of detached provisos, provider budget fallback and date labeling.
- **Frontend** — ESLint, TypeScript and the Vite production build passed. Vite required an unsandboxed rerun after Windows returned a workspace path-resolution error in the sandbox.
- **SQLite** — Read-only `PRAGMA integrity_check` returned `ok`. `PRAGMA foreign_key_check` returned zero rows.
- **Windows launcher** — A cold launch with a separate SQLite copy and temporary loopback ports reported classifier readiness and all 2,381 BM25/FAISS evidence chunks. FastAPI and the Vite proxy agreed on the English comparison, Kannada partial coverage, provider-disabled fallback, and the legacy Scenario Analyzer response. The launcher also checked frontend assets and API proxy readiness. Browser handoff and physical-device interaction were outside this smoke check.

## Limitations

Intent recognition is conservative and phrase-based. Implicit, mixed-language and multi-domain phrasing can miss a coverage cue. Side-by-side wording avoids inferential legal comparisons. Verified statutory and case-law coverage remains incomplete. The official Kannada Constitution text remains unindexed. Exact excerpts and citations do not establish claim entailment. Extraction artifacts can make an otherwise eligible passage unsuitable for the provider pilot. Independent legal and Kannada correctness review and any live provider quality, latency or billing evaluation remain pending.

## Desktop synchronization

Use the verified incremental bundle and SHA-256 checksum in `artifacts/sync/`. Keep the existing SQLite database, model installation and FAISS artifacts. Stop the existing launcher processes before synchronizing so the next launch imports the updated backend. In PowerShell, from the desktop checkout:

```powershell
$amendLensBundle = (Resolve-Path 'C:\path\to\AmendLens-Phase-7.3.bundle').Path
Get-FileHash -Algorithm SHA256 -LiteralPath $amendLensBundle
git status --short
git rev-parse HEAD
git bundle verify $amendLensBundle
git bundle list-heads $amendLensBundle
git fetch $amendLensBundle refs/heads/main
git merge --ff-only FETCH_HEAD
git log -1 --oneline
.\START_AMENDLENS.bat
```

Compare the SHA-256 with the delivered checksum before fetching. Start from a clean checkout at the Phase 7.2 baseline or a clean descendant that can fast-forward. Verify local health, classifier and retrieval readiness, and submit a sample awareness query through the Vite proxy. No APK packaging or later phase was started.
