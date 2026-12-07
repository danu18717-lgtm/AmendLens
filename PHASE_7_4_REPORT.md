# Phase 7.4 · Evidence-grounded AI generation

Phase 7.4 builds on desktop-verified commit `a37032bfb1edf0938e223c798d96ad207930e022`. Awareness retains its request, response statuses, source and usage fields, and legacy Scenario Analyzer compatibility. The additional `qualification_evidence_ids` field points into the existing evidence list. The frontend, navigation, Windows launcher, classifier threshold of 0.35, taxonomy 0.2.0 and installed 2,381-chunk hybrid corpus remain the Phase 7.3 versions.

## Evidence and generation

1. The existing classifier and retrieval service select evidence, then the awareness router checks explicit references, verified coverage and scope. Direct wording requests, incomplete and unrelated questions, missing statutory text and partial coverage use deterministic paths. The archived Code on Wages remains unapproved. Physical assault and unpaid wages still require verified current statutory text.
2. The backend selects a versioned prompt from `backend/app/awareness_prompts.py` and constructs a bounded packet of verified source units, IDs and output language. The normal pilot explains a single constitutional Article. Server opt-in adds qualified comparisons and amendment explanations. Comparisons preserve both requested sources. Reviewed amendment records can pull corresponding indexed wording from the same edition. The scenario and partial templates remain reserved for a controlled later evaluation. Partial results currently use deterministic wording and explicit gaps.
3. Adapters request structured output through the existing OpenAI, Anthropic and Gemini transports. Prompt version 7.4.1 separates trusted instructions from serialized evidence and requires abstention when evidence cannot support the explanation. Basic instruction signatures in a query, selected source or returned claim trigger deterministic bypass or fallback.
4. Local validation checks strict JSON and declared language, Kannada script, citation membership, verbatim quotations, mandatory comparison and qualification IDs, and full quotation of qualified units. Preliminary checks cover typed Article, section and amendment numbers, literal dates and named amendments, unsupported high-risk legal terms, textual anchors, negation and common qualification markers. A failed check discards the generated response and preserves indexed evidence. English textual checks and Kannada script detection have different coverage.
5. Successful output labels AI explanation text separately from the verbatim supporting quote and authoritative evidence array. The API assembles citations, important qualification IDs, limitations and the awareness disclaimer from server records. Kannada prose is marked as an AI explanation. Its source quotations use the official English text.

Women's reservation lookups show reviewed insertion evidence alongside the available verified clauses of Article 334A, including the delimitation, duration and rotation conditions. The response separates the Act title year and any effective date recorded in a footnote from actual implementation. Incomplete retrieval of the four conditions is disclosed. These questions stay deterministic in this pilot.

## English and Kannada mock examples

The frozen Article 21 fixture cites `constitution:1:21`, The Constitution of India, PDF page 42. Its official English source contains “except according to procedure established by law.”

- **English mock** — “The text protects life and personal liberty. No person may lose either except under a procedure established by law.”
- **Kannada mock** — “ಈ ಅನುಚ್ಛೇದವು ಜೀವ ಮತ್ತು ವೈಯಕ್ತಿಕ ಸ್ವಾತಂತ್ರ್ಯವನ್ನು ರಕ್ಷಿಸುತ್ತದೆ. ಕಾನೂನಿನಲ್ಲಿ ನಿಗದಿಪಡಿಸಿದ ಕಾರ್ಯವಿಧಾನದ ಹೊರತಾಗಿ ಯಾರನ್ನೂ ಇವುಗಳಿಂದ ವಂಚಿಸಲಾಗುವುದಿಲ್ಲ.”

These sentences are hand-authored offline fixtures. The application exercises transport, validation and publication using them. Independent Kannada language and legal review remain pending.

## Privacy and security assessment

Scenario preparation makes a closed local representation of possible issues and requested language. Synthetic inputs combine names, phone numbers, emails, home addresses, government IDs and bank account numbers with supported issue cues. The result contains only finite issue labels. This approach excludes free text wholesale, including sensitive details outside the tested formats. It does not verify the citizen's assertions or guarantee anonymity. Even a closed issue label can be sensitive or incorrect. Neither the raw scenario nor the prepared labels, uploads or user identifiers are sent to external providers. The HTTP adapters reject extra packet and evidence fields, use fixed HTTPS endpoints, disable redirects and environment proxy use, and keep credentials in headers on the server.

The existing in-flight coalescing saves duplicate authorized provider attempts without persisting generated text or citizen inputs. Provider bodies are bounded. Claims can pass preliminary checks despite unsupported nuance, omitted context, altered scope or fabricated prose with overlapping terms. Instruction screening is heuristic and cannot recognize every encoding, paraphrase or language. Exact quotes cannot prove entailment. Known limitations include extraction artifacts, abbreviated or spelled-out date variants, incomplete multilingual lexical checks and a limited indexed statutory corpus. These are reasons to retain source fallback and reserve full claim-level review for Phase 8. A later scenario pilot would need separate approval, a defined fact schema and reidentification and bilingual review before any external transmission.

## Provider pilot setup

GPT-5.4 mini snapshot `gpt-5.4-mini-2026-03-17` is the provisional candidate. Claude Haiku 5.5 `claude-haiku-5-5` is the cost challenger. Both model IDs are documented by the providers. Availability for this project, legal-use constraints, latency and quality have yet to be verified with an account. [OpenAI model documentation](https://developers.openai.com/api/docs/models/gpt-5.4-mini) · [Anthropic model documentation](https://platform.claude.com/docs/en/models/haiku-5-5/overview)

For this checkpoint, retain `AMENDLENS_LLM_PROVIDER=disabled` and `AMENDLENS_LLM_ALLOW_BILLABLE=false`. Use the mock harness below for the full generation pipeline. After separate approval for a paid synthetic pilot, choose one provider/model in the FastAPI process environment, configure its server-side credential and a separate internal pilot token via secret management, and verify applicable access, use and retention terms. The adapter requiring the selected credential reads it from the process environment. Keep the pilot token out of the APK and browser.

Use the cap settings in `.env.example` for input/output tokens, deadline, maximum attempts, daily tokens and daily request count. Set paired input/output rates per million tokens and `AMENDLENS_LLM_DAILY_USD`. External calls remain blocked without a spend cap even with credentials, billable opt-in and the pilot header. Each attempted request, including a retry, reserves one count and the configured maximum input/output spend. Complete reported token usage reconciles that reservation at configured rates. Unknown usage keeps its reservation. Retries are limited to eligible HTTP 429 responses within the original deadline. Usage returned in the API comes from the provider. Dollar figures are estimates, since configured rates, cached usage and actual provider billing may differ. Per-worker quotas reset on restart. Public or multi-worker service requires a durable shared quota, rate limiting and provider-side spending controls before activation.

No OpenAI, Anthropic or Gemini credential was present in the verification environment. The offline implementation and harness are complete. All provider-facing cases in this phase used deterministic mocks or local fake transports. Account eligibility, external quality, provider latency, token consumption and billing were unmeasured.

## Reproduce the offline evaluation

```powershell
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path 'artifacts/models/BAAI-bge-m3-phase6').Path
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m backend.awareness_phase74 --output .pytest_cache/awareness-phase74.json --compare-threads 12
```

The harness reads the 24 frozen prompts and verifies canonical SHA-256 `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`. It reuses the installed offline models and index without downloads or rebuilds. The benchmark injects a synthetic provider with a separate test quota so grounding and budget tests answer different questions. The first replay exhausted the normal daily reservation on two mocked cases with no usage field. Production quota settings stayed at their existing defaults plus the new explicit attempt-count and spend controls.

## Evaluation and performance

The final frozen replay matched **24 of 24 expected outcomes**, 12 per language. Eight requests passed the mock generation path and 16 bypassed it. All 16 cases with required evidence IDs preserved them in both the mock and provider-disabled responses. The two women's reservation cases included all four Article 334A clauses. A preliminary run exposed a false rejection when a Kannada condition was attached to a noun. The final run and a targeted regression test passed after expanding the condition marker.

| Local stage | Median | p95 |
| --- | ---: | ---: |
| XLM-R classifier | 134.28 ms | 378.44 ms |
| Retrieval ranking, including BGE-M3 and FAISS | 505.29 ms | 2,173.21 ms |
| Complete retrieval pipeline | 510.04 ms | 2,612.34 ms |
| Awareness routing and sufficiency | 1.10 ms | 10.37 ms |
| Prompt construction | 4.02 ms | 5.83 ms |
| Structured validation | 0.73 ms | 1.62 ms |
| Complete in-process request | 515.26 ms | 2,618.72 ms |

The process used four PyTorch threads and peaked at **4.51 GiB** working set with both local models. Each case ran once after warm-up. Prompt and validation timings come from the eight mock explanation cases. Other stages report only cases that ran the stage, so their medians do not add up. These timings omit HTTP, queueing, cold startup and real provider latency.

Local inference dominated the measured time. The complete p95 ranged from roughly 490 ms in the first replay to 2,619 ms in the final replay while other local verification work was underway. In a four-query thread sample, median retrieval-pipeline time was 949 ms at four threads and 600 ms at twelve threads. The sample is too small and system load too variable to attribute the earlier desktop delays to thread count or to change the launcher default. Provider-disabled requests now skip context compression, packet construction and validation. No retrieval ranking changes were needed for performance.

## Verification

- **Backend** — All 105 configured-model tests passed. The targeted awareness suite passed 42 tests covering bilingual output, unsupported claims, invented IDs and dates, omitted qualifications, instruction injection, malformed responses, timeout and budget fallback, and synthetic privacy cases.
- **Frontend** — ESLint, TypeScript and the Vite production build passed.
- **SQLite** — The current database passed read-only `PRAGMA integrity_check` and returned zero rows from `PRAGMA foreign_key_check`.
- **Frozen inputs** — Git confirmed the Phase 7.1 case and snapshot files, frontend and Windows launcher matched the baseline. The offline index retained 2,381 chunks and corpus fingerprint `c0f93a370040d26c9f9b98552c0f5b0db6b8888a559bb0869cc629504198ff5f`.

## Desktop synchronization

Compare the delivered SHA-256 with `Get-FileHash -Algorithm SHA256` before importing the bundle from `artifacts/sync/`. On the desktop checkout at the Phase 7.3 baseline, stop the existing service processes and keep the local database and model artifacts. Run the following commands.

```powershell
$amendLensBundle = (Resolve-Path 'C:\path\to\AmendLens-Phase-7.4.bundle').Path
git status --short
git rev-parse HEAD
git bundle verify $amendLensBundle
git fetch $amendLensBundle refs/heads/main
git merge --ff-only FETCH_HEAD
.\START_AMENDLENS.bat
```

The final product remains an installable Capacitor Android APK using deployed FastAPI over HTTPS. Models, legal data, generation and credentials stay server-side. Phase 7.5, Phase 8, paid provider testing and packaging are outside this checkpoint.
