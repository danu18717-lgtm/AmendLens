# Phase 7.6 · Structured legal responses

This phase builds on desktop baseline `75b2e9a8a54149b765d90ea1deca5a9f9cbca3a1`. The new `POST /api/awareness/structured` route returns a versioned mobile-oriented answer. The existing awareness endpoint continues to provide `answer_text`, and the Scenario Analyzer retains its response shape. Both awareness endpoints use the same retrieval and provider policy.

## Response design

Each response has a status, language, question intent, summary claim ID, ordered sections and processing metadata. The formatter uses the verified material already retrieved to include relevant explanation, comparison, Article, amendment, statute, condition, reference, gap or clarification sections. Straightforward responses have a short answer and expandable official wording. Unsupported scenarios show a coverage notice and any eligible reference-only links. Supported scenario explanations remain tied to verified wording and distinguish a legal rule from facts about an individual's situation. Possible next steps are limited to checking verified wording and its scope.

Claim and evidence IDs connect mobile cards to canonical records. The official quotation is stored once in the structured response. Evidence records include the document title, PDF page range, URL, source version, verification status, source language and available recorded effective date. Reference-only links have a separate collection and cannot substantiate claims. Generated claims point to their checked quotation spans. Deterministic prose records its source IDs during formatting. Validation rejects missing associations, invalid IDs, empty sections and out-of-range quotation spans. This is structural validation. Phase 8 retains full claim-level verification.

Article 51A(k) now describes the duty to provide opportunities for education. Comparisons can summarize the distinct subjects of supported provisions and retain separate explanations. Article 334A conditions stay linked to all four clauses. Clause labels no longer repeat the bare clause number after its full reference. The response preserves the distinctions among Act title years, recorded effective dates, constitutional insertion and practical implementation. It does not infer an election timeline.

English and Kannada share identifiers and section types. Kannada cards use localized section titles and disclaimers, while the source cards identify the authoritative English wording. Romanized inputs retain the existing bounded normalization policy.

## Examples

**English lookup** — “Article 14. Everyone in India is entitled to equality before the law and equal protection by the law.” The official-quotations section points to the exact indexed English wording. A comparison with Article 17 gets a joint summary and a section explaining the two provisions separately.

**Kannada conditions** — The summary for the women’s reservation case reads “ಅನುಚ್ಛೇದ 334A ಪ್ರಕಾರ ಮೀಸಲಾತಿ ಜಾರಿಗೆ ಬರಲು ಕೆಲವು ಷರತ್ತುಗಳು ಪೂರ್ತಿಯಾಗಬೇಕು.” The conditions section covers publication of relevant census figures, delimitation, duration, rotation and existing representation. The official-quotations section points to clauses (1)–(4).

**Unsupported salary scenario** — The response identifies the employment evidence gap and omits statutory evidence and legal next steps. A reference-only link may be shown separately. It does not supply a section, remedy or deadline.

Machine-readable examples are in the evaluation output. See the [API compatibility guide](AWARENESS_STRUCTURED_API.md), [versioned schema](data/metadata/awareness-structured-v1.schema.json) and [structured evaluation cases](data/evaluation/awareness_phase76_v1.json).

## Browser startup investigation

The reported partially styled first load was not reproduced. I used the unchanged Windows launcher with an isolated SQLite copy and temporary loopback ports. The Chromium-based in-app browser showed the expected grid and all five navigation tabs on its first visit, after a warm reload and in the 390 px mobile preview. Kannada rendered in the preview and remained selected after reloading. The console showed no warnings or errors during these checks.

Vite served the transformed entry module and stylesheet with HTTP 200. The browser had the injected stylesheet on first observation. The direct CSS route returned `text/css`, contained navigation rules and returned HTTP 304 for a matching ETag. Launcher checks for Vite client, React refresh, stylesheet and proxy readiness passed. These checks did not capture the original transient frame or reproduce the user's existing Chrome profile and cache state. Its root cause remains unconfirmed. No frontend change was made.

## Offline evaluation

The benchmark replays the 24 frozen Phase 7.1 prompts, the 18 Phase 7.5 bilingual prompts and the 13 new structured prompts. It verifies the unchanged frozen case digest `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0` and loads the same 2,381-chunk verified index. The frozen explanation cases use the existing mock fixture. The bilingual and structured cases use providers disabled. The structured run measures both response shapes from the same retrieval result and records uncompressed UTF-8 JSON bytes. It checks required and absent sections, source IDs, byte-for-byte source excerpts, presentation and provider boundary behavior.

```powershell
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path 'artifacts/models/BAAI-bge-m3-phase6').Path
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m backend.awareness_phase76 --output .pytest_cache/awareness-phase76.json
```

## Results and performance

All **55 offline cases passed**. The 24 frozen cases included eight mock explanations. All 18 bilingual and 13 structured cases used providers disabled. The structured set preserved exact source text, omitted unsupported legal steps and returned all required Article 334A conditions. No independent reviewers took part.

| Measure | Median | p95 |
| --- | ---: | ---: |
| Structured cases, total in-process request | 240.89 ms | 292.09 ms |
| Structured projection alone | 0.28 ms | 1.16 ms |
| Legacy JSON on the same 13 queries | 1,317 bytes | 6,869 bytes |
| Structured JSON on the same 13 queries | 2,173 bytes | 8,747 bytes |
| Frozen replay, Phase 7.5 | 650.79 ms | 1,329.61 ms |
| Frozen replay, Phase 7.6 | 277.54 ms | 563.54 ms |

The structured simple lookup was 1,653 bytes and the Kannada reservation response was 10,902 bytes, the largest structured sample. Card metadata increased payload size. The cards resolve the original quotations from the canonical source records. Peak benchmark working set was **4.51 GiB**. The frozen comparison uses separate desktop runs at four PyTorch threads. Variable load and working-set behavior prevent attributing the difference to the projection. These are warmed, in-process timings and uncompressed response sizes. They do not measure mobile network or WebView performance.

## Verification

- **Backend** — All 123 configured-model tests passed. The awareness regression subset covered 60 cases, including malformed structures, absent evidence, out-of-range spans, fallback and API compatibility.
- **Schema** — A wire-format round trip identified a required clarification field that clients received only when populated. The versioned schema now declares it optional and the API response is checked against the same typed contract.
- **Frontend** — ESLint, TypeScript and the Vite production build passed. The browser checks are recorded above.
- **SQLite** — Read-only integrity returned `ok` and the foreign-key check returned zero rows.
- **Direct API and frontend proxy** — English Article lookup, Kannada amendment significance and reservation, unpaid salary coverage, and provider-disabled fallback agreed over both routes. The legacy awareness and Scenario Analyzer contract checks passed. The launcher reported threshold 0.35, taxonomy 0.2.0 and all 2,381 offline evidence chunks ready.

## Limitations

Verified statutory coverage remains incomplete. The response type can present verified statutes as they become available. The statute-card unit test uses a synthetic fixture, and taxonomy coverage does not by itself establish a legal source. Exhaustive case-specific advice and procedural next steps remain outside the verified corpus. Constitutional timing and coverage can depend on facts outside the index. Independent Kannada and legal review are pending. The benchmark checks selected behaviors and provenance. External provider performance and billing remain unmeasured.

## Desktop synchronization

Compare the separate SHA-256 checksum with the bundle before importing it into a clean Phase 7.5 desktop checkout. Keep the installed database and model artifacts. Stop the local servers before switching to the new commit.

```powershell
$amendLensBundle = (Resolve-Path 'C:\path\to\AmendLens-Phase-7.6.bundle').Path
Get-FileHash -Algorithm SHA256 -LiteralPath $amendLensBundle
git bundle verify $amendLensBundle
git fetch $amendLensBundle refs/heads/main
git merge --ff-only FETCH_HEAD
.\START_AMENDLENS.bat
```

The final product remains an installable Capacitor Android APK talking to deployed FastAPI over HTTPS. The five-tab frontend, launcher, models and offline index were preserved. Full Ask integration, Phase 7.7, Phase 8, paid provider testing and Android packaging remain outside this checkpoint.
