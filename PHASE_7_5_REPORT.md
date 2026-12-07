# Phase 7.5 · Bilingual intelligence and citizen-friendly explanations

Phase 7.5 starts from desktop-verified commit `2684e10cbbc0e337669ef40c4878fef1ef9144ff`. The awareness API now returns plain-language English and Kannada in `answer_text`. The original wording, source ID, source URL, PDF page and provenance stay in `evidence`. An additive `effective_date` field carries the date recorded for individual reviewed changes. The Scenario Analyzer, frontend navigation and Windows launcher retain their existing contracts.

## Explanation and language

- **Amendment significance.** The formatter joins reviewed notes to the indexed wording of their targets in the same edition. It distinguishes an insertion from a substitution and includes the Act title year and the footnote’s effective date when available. Known whole-predicate forms produce a plain-language explanation. A mapping alone identifies a change and prompts an explicit significance limitation.
- **Questions and comparisons.** Matching English or Kannada provisions can be explained side by side. Rights and duties overviews use the indexed constitutional structure. Direct wording, incomplete, out-of-scope, partial evidence, provider failure and missing statutory coverage retain distinct paths.
- **Women’s reservation.** The explanation distinguishes the amendment recording the insertion, recorded commencement and practical application. It draws the census publication, delimitation, 15-year duration, the provisions to which continuation is subject, subsequent rotation and existing representation from all four Article 334A clauses. The exact wording stays available. The output gives no election timeline or unverified implementation date.
- **Terminology.** The [versioned terminology resource](data/metadata/bilingual-terminology-v1.json) contains common bilingual labels, Kannada headings and bounded spelling, mixed-language and Romanized aliases. The API keeps the requested output language. It uses one accessible written register for answers to formal and everyday queries. Arbitrary transliteration and language guessing are outside this release. Kannada prose is explanatory. Official English remains authoritative.
- **Safety.** Whole-predicate matching preserves scope and source qualifications when paraphrasing. The existing provider validation, privacy, authorization, quota and fallback controls still apply. Citizen requests remain local. No billable requests, index rebuilds, model downloads, retraining or unreviewed source approvals occurred.

## Bilingual response examples

The question “Which amendment introduced the right to education?” is answered using the verified amendment note and Article 21A. The server obtains the amendment number, Act year, recorded date and age range from those records.

**English**

> The 86th Constitutional Amendment Act, 2002, added Article 21A. The official footnote records 1 April 2010 as the effective date of this change.
>
> Article 21A. The State must provide free and compulsory education to all children aged 6 to 14. The State decides how to provide it through law.

**Kannada**

> 2002ರ 86ನೇ ಸಂವಿಧಾನ ತಿದ್ದುಪಡಿ ಕಾಯ್ದೆ ಮೂಲಕ ಅನುಚ್ಛೇದ 21A ಸೇರಿಸಲಾಯಿತು. ಅಧಿಕೃತ ಅಡಿಟಿಪ್ಪಣಿಯ ಪ್ರಕಾರ ಈ ಬದಲಾವಣೆ 1 ಏಪ್ರಿಲ್ 2010ರಂದು ಜಾರಿಗೆ ಬಂತು.
>
> ಅನುಚ್ಛೇದ 21A. 6ರಿಂದ 14 ವರ್ಷದ ಎಲ್ಲ ಮಕ್ಕಳಿಗೂ ರಾಜ್ಯವು ಉಚಿತ ಮತ್ತು ಕಡ್ಡಾಯ ಶಿಕ್ಷಣ ನೀಡಬೇಕು. ಅದನ್ನು ಹೇಗೆ ಒದಗಿಸಬೇಕು ಎಂಬುದನ್ನು ರಾಜ್ಯವು ಕಾನೂನಿನ ಮೂಲಕ ನಿರ್ಧರಿಸುತ್ತದೆ.

The API separately supplies the archived wording and the reviewed footnote from the Constitution of India, PDF page 42. The significance question also explains the changed early-care wording in Article 45 and the parent or guardian duty under Article 51A(k), keeping their different legal roles visible.

## Evaluation method

The [new versioned case set](data/evaluation/awareness_phase75_v1.json) includes constitutional questions, conversational and Romanized Kannada, mixed-language requests, ambiguity, unsafe instructions, unsupported scenarios, and provider fallback. Automated checks cover routing and intent proxies, selected language, required phrases and exclusions, source membership, byte-for-byte quotations, and separation of explanatory prose from evidence IDs. These checks indicate relevance and terminology consistency on the cases covered. They do not establish naturalness, reading level, faithful meaning across all variants, or legal completeness. The [independent review rubric](data/evaluation/PHASE_7_5_REVIEW_RUBRIC.md) covers those dimensions and material legal errors. Independent linguistic and legal review remain open.

The frozen Phase 7.1 prompts and snapshot remain unchanged. The benchmark checks canonical digest `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0` and the local 2,381-chunk index. It uses the Phase 7.4 mock provider only for frozen explanation cases and disables providers for the new set. It runs classifier and retrieval once per processed prompt. No external model requests were made.

```powershell
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path 'artifacts/models/BAAI-bge-m3-phase6').Path
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m backend.awareness_phase75 --output .pytest_cache/awareness-phase75.json
```

## Evaluation results and performance

All **24 frozen prompts** matched their expected routes and evidence. Eight used the offline Phase 7.4 generation fixture. All **18 new synthetic prompts** passed their route, evidence, language, expected-content and exclusion checks. These comprised eight English and ten Kannada responses, including mixed and Romanized inputs. Both reservation cases retained Articles 334A(1)–(4). The new tests used providers disabled. The result includes no independent reviewer scores. Per-case results are in `artifacts/sync/AmendLens-Phase-7.5-evaluation.json`.

| In-process stage | Frozen median / p95 | New bilingual median / p95 |
| --- | ---: | ---: |
| Language normalization | 0.12 / 0.54 ms | 0.11 / 0.16 ms |
| Classification | 151.76 / 190.36 ms | 129.90 / 154.99 ms |
| Retrieval ranking | 497.33 / 1,175.10 ms | 419.53 / 702.72 ms |
| Routing and source selection | 1.21 / 5.38 ms | 2.38 / 6.79 ms |
| Explanation preparation | 0.07 / 3.33 ms | 0.34 / 2.92 ms |
| Response formatting | 0.16 / 0.52 ms | 0.18 / 0.47 ms |
| Total | 650.79 / 1,329.61 ms | 547.15 / 844.08 ms |

Phase 7.4 measured **515.26 / 2,618.72 ms** on the same frozen prompts and four local PyTorch threads. Phase 7.5 measured **650.79 / 1,329.61 ms**. The process peaked at **4.52 GiB** with both models, compared with **4.51 GiB** in the Phase 7.4 run. These are separate runs under variable desktop load, so differences cannot be attributed solely to the implementation. Retrieval and classification dominated the measured time. When a question needs linked amendment wording, the formatter reuses the verified in-memory snapshot and the selected records. It makes no additional retrieval or classifier calls. The timings exclude model startup, HTTP and actual provider latency. Stage statistics use only cases that ran the stage.

The initial replay exposed that console rendering made the indexed em dash look like a replacement character. The plain-language pattern now matches the actual indexed delimiter and leaves malformed text outside the rule. The final replay passed with the corrected delimiter.

## Desktop verification

- **Backend** — All 110 configured-model tests passed, including regression checks for dynamic age values, exact quotation preservation, bounded query aliases, and significance fallback when only a mapping exists.
- **Frontend** — ESLint, TypeScript and the production build passed.
- **SQLite** — Read-only integrity returned `ok` and the foreign-key check returned zero rows.
- **Direct API and Vite proxy** — The unchanged launcher started with an isolated SQLite copy on temporary loopback ports. Both endpoints agreed on English education, mixed and Romanized Kannada significance, Kannada reservation conditions, unpaid wage abstention and provider-disabled fallback. The legacy Scenario Analyzer response matched. The classifier and all 2,381 evidence chunks reported ready.

## Limitations

The normalization dictionary covers specific written and Romanized phrases. Unseen spellings and ambiguous mixed-language or voice transcription can still miss the intended route. Plain-language rules cover a subset of verified legal predicates. Outside that subset, the answer can provide exact primary wording or a limitation, with approved grounded generation available only under the existing server controls. Independent legal validation, Kannada register review, authoritative Kannada extraction and live provider quality are outstanding. Verified statutory coverage is still incomplete, so assault and employment gaps remain deterministic.

## Desktop synchronization

The bundle and SHA-256 file are in `artifacts/sync/`. Compare the checksum before importing. Use a clean Phase 7.4 desktop checkout with the services stopped. Keep the installed SQLite database, classifier and retrieval artifacts.

```powershell
$amendLensBundle = (Resolve-Path 'C:\path\to\AmendLens-Phase-7.5.bundle').Path
Get-FileHash -Algorithm SHA256 -LiteralPath $amendLensBundle
git bundle verify $amendLensBundle
git fetch $amendLensBundle refs/heads/main
git merge --ff-only FETCH_HEAD
.\START_AMENDLENS.bat
```

The final deliverable remains an installable Capacitor Android APK using the configurable deployed FastAPI HTTPS origin. Models, legal data, inference and credentials stay on the server. The existing response contract is usable by future mobile layouts, language switching and voice features. Physical keyboards, WebView behavior, voice and mobile network handling await their dedicated work. Phase 7.6, Phase 8, full Ask integration and APK packaging remain separate work.
