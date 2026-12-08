# Development status

## Phase 1 · Foundation

Phase 1 is implemented and checked. The workspace began empty. The development machine is Windows with Node 24, Python 3.13 via the Python launcher, an Intel i5-1334U, 16 GB of RAM and integrated Intel Iris Xe graphics. No ML runtime or GPU training was needed for this phase.

- Frontend: bilingual scenario intake with editable examples, a split evidence workspace, responsive navigation, and browser-local language and theme preferences. Explorer, conversation and history routes show their rollout status.
- Backend: FastAPI health and scenario submission contracts, validation that excludes scenario text from error responses, and SQLite schema version 1 with versioned sources and reviewed provision-to-footnote mappings. The database is empty by design.
- Files: implementation under `frontend/` and `backend/`, with Vite and TypeScript configuration at the root, plus the specification, architecture, implementation plan, dataset plan and README.

### Checks

- npm and Python dependencies installed. Python dependency consistency, ESLint, TypeScript and the Vite production build passed.
- Pytest passed 9 tests covering health, initialization, English and Kannada intake, invalid input and the unavailable response contract.
- Edge smoke checks passed for English and Kannada submissions through the live API proxy, persisted preferences, a 360 px viewport, navigation, keyboard skip link and connection error handling.
- Installation reported an ESLint 9 support warning. Backend tests reported one dependency warning. Full accessibility auditing and independent Kannada copy review are pending.

### Pending

Official ingestion, extraction and verification, ML and retrieval, generated legal guidance, explorer data, conversation history, administration, document processing and voice are later-phase work. No legal citations or analysis are returned at this checkpoint. See the README for local setup and demonstration.

The next step is Phase 2, beginning with verification and registration of official Constitution editions and a reviewable ingestion workflow. Phase 2 requires user approval.

### Windows startup verification

Directly opening index.html produced an empty React root in Edge. The file URL resolved the Vite entry point to file:///C:/frontend/main.tsx, and Edge blocked the module request from origin null. The HTML now shows startup guidance until React mounts. START_AMENDLENS.bat starts both services and checks the API directly and through Vite before opening localhost. A favicon removes the separate missing-resource console error.

The launcher passed a cold start and a repeat run. Edge confirmed a clean console on localhost, all 11 navigation destinations, both language submissions, the evidence panel, feature notices, persisted theme and 360 px layout. Lint, TypeScript, production build and 9 backend tests passed. The existing Starlette test client dependency warning remains.


### Phase 1 mobile-first redesign

The current frontend uses five bottom navigation destinations, a grouped Explore index, an inline conversation with a viewport-aware composer, native evidence and attachment sheets, and local English and Kannada typography and theme preferences. Desktop includes an optional 390 × 844 preview. The starter and file-open instructions still apply. The API contract and database schema are unchanged.

Voice recognition, upload and parsing, contextual follow-ups, saved conversation history and real evidence require later phases. The evidence sheet shows the status of each category and the document picker keeps only a filename while open. The Vite build supports relative assets and a configurable API origin for future Capacitor integration. Phase 2 and APK packaging have not started.

Verification passed in Edge at 320 × 568, 360 × 800, 390 × 844, 412 × 915 and 430 × 932. Checks covered 44 px touch targets, navigation and sheet controls, scrolling, width containment, bundled Kannada rendering, theme persistence, local selection, live submissions in both languages and reduced-height composer visibility. Extra checks covered the 390 × 844 desktop frame, a 480 px viewport, a separately hosted FastAPI endpoint using VITE_API_URL and CORS, visible loading, transport errors, draft restoration, retry and dialog keyboard focus. Lint, TypeScript, production build and all 9 backend tests passed. Browser emulation was used for phone dimensions and resizing. Physical-device iOS and Android keyboards and WebViews await testing. Screenshots are in screenshots/mobile-first.

## Phase 2 · Official knowledge collection and ingestion

Collected, verified and ingested two unmodified Legislative Department-hosted Constitution PDFs. The English sixth pocket-size edition is dated 10 September 2026, and the fourth English–Kannada diglot is dated 11 November 2025. Both state coverage through the 106th Amendment. The exact publication days remain unconfirmed. The [edition manifest](data/metadata/constitution.json) records checksums and independent edition and verification dates.

- Added a five-source official registry, the requested dataset directories, and the reusable download, import, seed and quality report CLI.
- Added an additive SQLite migration and stored 1,201 page records with original text and positioned spans. The Kannada diglot had 403 flagged pages, including 399 possible legacy-font pages and four image-only or sparse pages. See the [quality report](data/metadata/EXTRACTION_QUALITY.md) and [structure assessment](data/metadata/CONSTITUTION_STRUCTURE.md).
- Added live metadata in the mobile Official evidence sheet and a read-only knowledge endpoint. Legal analysis still returns the Phase 1 unavailable response with no evidence.
- Verification passed for 20 backend tests, lint, TypeScript and the production build. Browser smoke checks covered live metadata, official links, bilingual submissions, dark Kannada and responsive navigation at the five Phase 1 portrait sizes, plus desktop preview and direct-file guidance. The existing Starlette test-client deprecation warning remains.

Phase 3 awaits approval. It will address extraction order, scoped footnote identifiers, Kannada decoding or OCR evaluation, and human-reviewed Article-to-footnote relationships. Phase 2 created no Article-to-footnote mappings and ran no training, RAG or generative AI.

## Phase 3 · Constitutional intelligence checkpoint

Implemented the English structure and amendment extractor, transactional schema version 3, reviewed marker-to-provision mappings, constitutional retrieval APIs, and the mobile Article Explorer, Amendment Explorer and timeline. The public history is the reviewed subset. Scenario analysis remains unavailable.

The extractor indexed 502 Article records, 876 clauses, 541 subclauses and 704 footer records. It extracted 480 explicit amendment references across 101 unique numbers. Visual checks on the specified Articles and Article 21 yielded 24 approved target links across 21 footnotes and 11 amendments. The index retains 643 unreviewed candidates, 40 unresolved footnotes and no duplicate provision keys.

The official English–Kannada PDF is preserved unchanged. Its Kannada text layer uses legacy encoding, confirmed by the embedded Nudi fonts and the Latin destinations in a ToUnicode map. The Kannada extraction remains under review. Source links and UI translations remain available, while the authoritative searchable text comes from English. See the [mapping report](data/metadata/CONSTITUTION_MAPPING.md) and [Kannada report](data/metadata/KANNADA_REMEDIATION.md).

Browser emulation passed at all five previously approved portrait sizes. Screenshots are in screenshots/phase-3. All 34 backend tests, TypeScript, lint and the production build passed. The existing Starlette test-client deprecation warning remains. Phase 4 has not started. Corpus-wide review and Kannada Unicode remediation remain open.

## Phase 3.1 · Constitutional knowledge refinement

The index now has 57 visually reviewed links across 49 footnotes and 21 public amendment numbers. The legacy unresolved count fell from 40 to 32. A separate reviewer workspace provides database-backed metrics, rendered PDF markers and audited decisions. The advisory rule was measured against a 28-case development set. Independent validation is pending and automatic publication and batch approval remain disabled. See [the Phase 3.1 report](data/metadata/PHASE_3_1_REVIEW.md).

Verification passed for 11 extraction and ingestion pytest cases and direct reviewer route checks. ESLint and TypeScript passed. A Vite production build passed with a temporary preserveSymlinks override required by the restricted workspace. Chrome verified dashboard rendering and note inspection against actual responses captured from the Python handlers. The full ASGI suite and real localhost connection could not be verified in the managed sandbox because local socket operations were restricted. Phase 4 has not started.

## Phase 3.2 · Mobile knowledge directory

The mobile redesign adds compact constitutional, Indian law and learning sections, floating capsule navigation and local bookmarks. The Act directory contains 106 verified enacted identities and 13 original source references. The index has 63 verified links across 52 footnotes and 23 amendment numbers. The original unresolved classification remains at 32.

The original Act viewer and reviewed footnote sections preserve official source references. Unavailable law, judgment and historical corpora remain labelled. Phase 4 has not started. See the [mobile directory report](data/metadata/PHASE_3_1_MOBILE.md).

Verification passed for 14 targeted Python tests, ESLint, TypeScript and the production bundle. Vite used the same temporary preserveSymlinks override needed by the managed workspace. Chrome tested 320 × 568, 360 × 800, 390 × 844, 412 × 915 and 430 × 932 with recorded responses from the actual backend handlers. The full live HTTP suite and remote PDF display remain unverified because the sandbox restricts sockets and network access. Browser captures are in screenshots/phase-3.1-mobile.

### Final verification and desktop synchronization

The application implementation is commit `41c9ec7`, with Phase 3.1 commit `b2995e1` and Phase 3.0 commit `0a7a591` in its ancestry. The documentation closeout follows as a separate commit. The incremental bundle verified against the desktop repository. The desktop `main` remains at `0a7a591` because the managed session denied writes. All 76 tracked files matched the index and there were no staged changes.

| Database measure | Desktop before synchronization | Phase 3.2 index |
| --- | ---: | ---: |
| Article records | 502 | 502 |
| Detected footnotes | 704 | 704 |
| Explicit references | 480 | 480 |
| Amendment numbers in explicit references | 101 | 101 |
| Amendments with reviewed provision links | 11 | 23 |
| Verified provision links | 24 | 63 |
| Reviewed footnotes | 21 | 52 |
| Unresolved footnotes under the extraction classification | 40 | 32 |

The Phase 3.2 directory returned 106 verified enacted identities and 13 original Act references, including the 100th Act in the local official archive. The remaining 93 references are pending collection. The public directory distinguishes enacted identities, linked original Acts, and reviewed constitutional relationships. Candidates and unresolved relationships remain in the reviewer workflow. The review audit table exists in Phase 3.2 and contained zero local decisions in the verification database. Automated promotion and batch approval remain disabled pending independent validation.

- SQLite integrity and foreign key checks passed on both repository databases. Both archived Constitution PDFs matched their registered SHA-256 digests. A SQLite backup of the desktop database upgraded via the actual startup initialization, ingestion and indexing steps to 63 links across 52 footnotes and 23 amendments, with both PDFs recognized as duplicates. Integrity and foreign keys passed again.
- All 38 backend pytest cases passed with one Starlette dependency deprecation warning. The ASGI tests ran in process with a temporary event-loop adapter for the sandbox's socket restriction. They exercised the administrative review and audit flow using test data.
- ESLint and TypeScript passed. The plain Vite production build encountered a managed-filesystem realpath permission error. The production build passed using a temporary preserveSymlinks configuration. There is no standalone frontend test command.
- Chrome passed the browser smoke checks at all five requested portrait sizes with captured responses from the Phase 3.2 backend handlers. Checks covered the five-tab pill, all Explore categories, global search, Act directory and detail, footnote evidence, Rights, Duties, Directive Principles, Articles, Schedules, Preamble, timeline, bookmark persistence, Kannada, dark theme and scenario submission.
- The browser loaded the running desktop timeline and received live responses through Vite for health and constitution statistics. They returned schema 3 and the older 24-link index. A fresh desktop launch, Phase 3.2 live HTTP, browser administration and embedded remote PDF rendering remain unverified in this session.
- The official consolidated PDF and its Appendix I reference, the 106th Act Gazette PDF and the 48th Act PDF in the Bombay High Court archive were checked. The live remote reachability of every Act URL was not verified.

Independent mapping validation, schedule table extraction and Kannada Unicode extraction remain pending. English is the searchable legal text and the official Kannada edition is available as a PDF. Phase 4 has not started.

## Phase 4 · Official legal catalogue checkpoint

The proposed 14-domain taxonomy is exported as `legal_domains.json` at version 0.1.0, with stable numeric IDs, definitions and annotation rules. It awaits label approval. The external inference protocol has no registered implementation.

The starter catalogue covers Constitutional and Fundamental Rights, Consumer Protection, and Legal Aid and Access to Justice. It contains two official Act references from India Code, one Supreme Court judgment reference, and one NALSA legal aid reference. The India Code references were confirmed from indexed official material. Direct retrieval could not be confirmed in this environment. Counts of newly archived verified Acts, indexed statutory sections, and newly archived verified judgments are all zero. The legal schema separates source references, archived editions, reviewed provisions, and reviewed relationships. There was no change to the preceding constitutional amendment collection coverage.

Indian Laws, Court Judgments and Legal Aid show searchable official references, details and bookmarks. Explore search includes the catalogue. Legal Remedies links to indexed Articles 32 and 226. Constitutional History links to the existing timeline. The dictionary retains the official Article 366 definitions.

All 40 backend tests were exercised. Thirty-nine passed on the first run. The redirect test passed when rerun with temporary files under the writable workspace after a Windows sandbox cleanup failure. The ASGI tests used a temporary event-loop adapter. TypeScript, ESLint and the production build with the workspace preserveSymlinks override passed. Chrome tested five portrait viewports using Phase 4 handler data and intercepted requests. The copied SQLite database passed integrity and foreign key checks. Phase 4 TCP startup and remote PDF viewing remain unverified. See `screenshots/phase-4-legal-detail.png`.

The shell could not resolve India Code for direct PDF acquisition. The existing ingestion CLI supports browser-acquired PDFs with verified manifests, and its link command publishes compatible verified editions to the legal catalogue. Authentic source collection across the other domains, archival ingestion, section review, jurisdiction and commencement research, and original Amendment Act collection remain incomplete. Schedule work and independent footnote validation remain open. Automated promotion and batch approval remain disabled. Phase 5 has not started.

### Phase 4 follow-up, corpus coverage and Colab compatibility

The [taxonomy comparison](data/metadata/LEGAL_TAXONOMY_COMPATIBILITY.md) records exact proposed IDs and keys, classification boundaries, paired English and Kannada examples and an annotation policy for overlaps and abstention. The Phase 4 brief matches the proposed order and domain names. The private Colab encoder and output column order were unavailable, so the 14-logit shape is compatible and the semantic mapping remains unverified. The proposed export is unchanged.

Six indexed India Code references expand the catalogue to eight Acts, one judgment and one legal aid reference across nine domains. Direct PDF acquisition could not be completed in this session. The [acquisition queue](DATASET_PLAN.md) lists the official PDF locations checked in indexed material. No statutory sections or new verified archival editions were added to the public corpus.

The legal section import command checks a linked archive's SHA-256 against the registered digest and review manifest, then indexes only operator-reviewed offsets from unflagged document pages. The fixture test confirmed cross-page extraction, idempotence and rejection of a modified archive. A copy of the workspace database reported SQLite integrity OK and no foreign key violations. Both existing archived Constitution PDFs matched their stored SHA-256 values. Phase 5 has not started.

### Proposed taxonomy 0.2.0 and expanded reference coverage

The owner confirmed the 14 Colab numeric IDs. The export preserves the positions and classification boundaries, records the two legacy key aliases, and adds bilingual annotation examples and machine-readable review states. Real out-of-scope records can use an all-zero vector. Pending clarification has no supervised target. The taxonomy remains proposed.

Five India Code references extend the public catalogue to all 14 proposed domains, with 13 Act references, one judgment reference and one legal aid reference. India Code shell retrieval still failed at DNS resolution. No newly verified archival editions or published statutory sections were added. Document status fields remain unassessed where commencement or lifecycle verification is pending.

The First Amendment Act reference was added from indexed Legislative Department material, bringing original Act source references to 14 of 106. The existing local archive count remains one. Pytest passed all 42 backend tests using the sandbox event-loop adapter, with the existing Starlette warning. The amendment directory tests passed again after adding the reference. ESLint, TypeScript and the production build with the sandbox Vite override passed. All 14 domain filters returned catalogue results, and a copied SQLite database passed integrity and foreign key checks.

### Bilingual scenario pilot and continued official sourcing

Prepared 100 new bilingual groups with 200 pending-review records in data/training. The existing 79 bilingual seed groups remain unchanged. Automated validation found no structural errors or normalized exact duplicates. A lexical screen and manual seed-boundary audit are documented in the quality report. The remaining 1,642 records are pending pilot review. Model training and Phase 5 have not started.

Added the Legislative Department source for the Eightieth Amendment Act, 2000 at the page where the enacted Act begins. The preceding cover and explanatory material refer to a different year. The directory now has 15 original Act references across 106 identities. The local archived Act count remains one because the shell could not resolve the official host for acquisition. All three discovery tests passed.

### Pilot refinement checkpoint

The original pilot and taxonomy remain reproducible. The refined pilot and combined Colab review export use a unified pending family crosswalk of 179 bilingual groups and 113 families. The data tools normalize canonical keys and aliases, accept partial masks, preserve null clarification targets, and keep families together for future splits. Three proposed overlap rewrites reduced artificial combinations. The annotation decision report records all seven seed concerns without relabeling original seeds. The 1,642 remaining records await review.

Official references for the Twenty-fourth and Sixty-first Amendment Acts take coverage to 17 of 106. The Legislative Department PDFs were confirmed through indexed official content. Direct acquisition still failed at DNS resolution, so the local Act archive count remains one. Phase 5 has not started.

### Full bilingual candidate dataset

Checkpoint 38 completes the candidate corpus at 2,000 records across 1,000 bilingual groups. The canonical and Colab exports, distribution, scenario-family crosswalk, review queue, generation and quality reports, proposed corrections and release manifest are under data/training. The existing 1,472 records were preserved exactly. All records remain pending and unsplit, with independent legal, semantic and Kannada review outstanding. Model training and Phase 5 have not started.

## Phase 5.7 · Local trained model integration

The verified XLM-RoBERTa export is configured as an optional, offline FastAPI classifier. The original label mapping, inputs, weights, and 0.35 threshold are preserved. The two language routes and clarification were exercised with actual weights through live loopback HTTP. Local replay reproduced 194 of 194 archived label sets. Existing reviewed evidence counts remained unchanged. See PHASE_5_7_LOCAL_ML_REPORT.md for timings, verification and deployment details. Phase 6 awaits approval.

## Phase 5.8 · Operational recovery accepted

The project owner synchronized the desktop checkout to `9903a0c1284b61d7075f07461f58ced6c0614016`, backed up the database and accepted the checkpoint after manual testing. Desktop startup, the mobile-first layout and floating navigation, direct and proxied ML readiness, all six live classification results, explicit UTF-8 decoding of Kannada API responses and backend health were verified. Schema version 3 returned 502 Constitutional Articles, 63 verified mappings, 52 reviewed footnotes, 23 amendment numbers with verified links, 106 enacted amendment identities, 15 legal catalogue entries and zero persisted duplicate provision keys.

The historical frontend failure's root cause remains unconfirmed. The experimental classifier missed the Criminal Law label on the English assault probe and returned Legal Aid on the vague English prompt. Default-browser handoff, native mobile keyboard behavior, remote PDF loading and the no-model and malformed-model startup cases remain unverified. See [the Phase 5.8 report](PHASE_5_8_REPORT.md) for the test scope and handoff baseline.

## Phase 6 · Multilingual Hybrid RAG

The accepted desktop commit and verified evidence are the starting baseline. Phase 4 knowledge expansion and independent legal and Kannada annotation validation remain open. The approved Phase 6 brief uses this baseline.

### Multilingual Hybrid RAG verification

Phase 6 development added a read-only, provenance-gated evidence corpus, BM25 retrieval, optional offline dense retrieval and FAISS indexing, a dedicated retrieval API and an independent bilingual evaluation benchmark. Live tests on the laptop from the writable checkout confirmed BM25 and BGE-M3/FAISS readiness over FastAPI and Vite using the accepted desktop database backup. The index contains 2,381 evidence chunks. Held-out selected Recall@1 was 0.875 English and 0.5625 Kannada in hybrid mode. Classifier guidance did not change selection on this corpus. Desktop fast-forward and acceptance remain pending. See [the Phase 6 report](PHASE_6_RETRIEVAL_REPORT.md) for the evidence inventory, verification, memory, latency and known coverage gaps. Phase 7 requires separate approval.

## Android deliverable

The final deliverable is a Capacitor Android APK that connects to the deployed FastAPI backend over a configurable HTTPS API origin. The browser remains the development and testing environment. Subsequent phases must preserve the mobile-first English and Kannada experience, floating navigation, Android safe areas and keyboard handling, native back behavior, microphone and file picking, explicit network and offline states, and permission and privacy controls.

The classifier, embedding model, vector index, legal database and future generative pipeline stay server-side unless a separate evaluation justifies on-device inference. Android packaging and device acceptance belong to a dedicated upcoming phase. Phase 6 desktop synchronization continues on its existing checkpoint.

### Phase 6.1 · Permanent offline launcher

The Windows launcher resolves the installed classifier, BGE-M3 and FAISS artifacts relative to the project. Explicit embedding and vector directory overrides may be absolute or project-relative. Startup requires direct and proxied BM25 and semantic readiness, the expected embedding model version, the index corpus fingerprint and the manifest evidence count. The launcher reports missing dependencies or invalid artifacts and performs no downloads or index rebuilds. The Scenario Analyzer contract is preserved. Desktop deployment of this launcher update is a separate fast-forward from the accepted Phase 6 commit.

Verified on Windows from the writable checkout using the desktop Python environment and a consistent read-only snapshot of the desktop database. Startup without model overrides and compatible relaunch both passed. Direct and proxied English and Kannada queries matched with 2,381 indexed chunks. The startup checks rejected an alternate index path on occupied ports, missing files, malformed JSON, and a same-length corrupt vector payload. The active servers stayed available after rejected launches.

## Phase 6.8 · Bilingual retrieval and evidence reliability

Two Kannada amendment regressions now resolve through source headings and reviewed links. The frozen evaluation remains unchanged. Hybrid selected Recall@1 improved from 0.8750 to 0.9375 in English and remained 0.5625 in Kannada. The local corpus, classifier threshold and permanent offline launcher are preserved. The Gazette wage-law archive is staged for separate provision review. See [the Phase 6.8 report](PHASE_6_8_RETRIEVAL_REPORT.md). Android delivery remains a dedicated Capacitor packaging phase. Phase 7 and Phase 8 have not started.

## Phase 7.1 · Generative model evaluation

The provider evaluation, proposed server-only architecture and retrieval-backed dry run are recorded in [the Phase 7.1 report](PHASE_7_1_MODEL_EVALUATION.md). Twenty-four bilingual cases were captured from the verified desktop API. Eight were eligible for an offline explanation test packet and no generative model calls were made. Credentials, approved usage and independent legal and Kannada review remain open. Current retrieval limitations, including the English unpaid-salary status, remain visible. Phase 7.2 awaits approval.

## Phase 7.2 · Provider-independent awareness backend

The separate awareness pilot supports OpenAI, Anthropic, Gemini and deterministic mocks. Live bilingual routing confirmed the English salary coverage correction, with no statutory text added. Provider calls remain disabled by default and no billable requests were made. See [the implementation and verification report](PHASE_7_2_PROVIDER_ARCHITECTURE.md). The current Scenario Analyzer, Android architecture and offline retrieval stack remain in place. Phase 7.3 requires separate approval.

## Phase 7.3 · Intelligent query routing and token optimization

The awareness endpoint now resolves both sides of explicit comparisons, checks recognized statutory gaps, renders bilingual source-grounded answers, and distinguishes reviewed amendment relationships from official reference links. The provider pilot retains full indexed qualifications within its input budget and coalesces identical authorized in-flight evidence packets. See the [implementation and verification report](PHASE_7_3_REPORT.md) for measured results and desktop synchronization.

The frontend and Scenario Analyzer remain on their existing contracts. The final deliverable is an installable Capacitor Android APK backed by a deployed FastAPI HTTPS origin. Phase 7.4, Phase 8 and Android packaging await separate approval.

## Phase 7.4 · Evidence-grounded generation

Implemented versioned prompts, conservative structured-output checks, bilingual mock fixtures, local-only closed scenario context and controlled request and spend reservations. Women's reservation lookups distinguish constitutional insertion from implementation and surface the indexed Article 334A conditions. External model evaluation awaits separately approved credentials and pilot spend. See the [Phase 7.4 report](PHASE_7_4_REPORT.md) for benchmark measurements, caveats and desktop synchronization. Phase 7.5, Phase 8 and APK packaging remain separate work.

## Phase 7.5 · Bilingual citizen explanations

Added versioned English and Kannada terminology, bounded Kannada spelling and Romanized aliases, deterministic explanations from verified amendment records and provisions, and separate plain-language and source fields. The evaluation and independent review rubric cover language quality, evidence, legal conditions and fallback. External providers remain disabled. [Phase 7.5 report](PHASE_7_5_REPORT.md)

The final delivery target remains an installable Capacitor Android APK with a configurable HTTPS backend. Phase 7.6, Phase 8, full Ask integration and APK packaging remain separate work.

## Phase 7.6 · Structured legal responses

Implemented the opt-in structured awareness response with bilingual section titles, evidence-linked claims, source cards, statutory and constitutional groupings, conditional coverage and clarification, and safe source-navigation actions. The legacy routes remain available. The desktop layout investigation and offline benchmark results are in the [Phase 7.6 report](PHASE_7_6_REPORT.md). Independent language and legal review remain open. Phase 7.7, Phase 8, live paid generation and Android packaging await separate approval.

## Phase 7.8 · Performance and safety

Desktop acceptance passed. The Windows launcher rejects incompatible running backends and starts successfully with the simplified dependency probe. Identical concurrent requests share in-flight work. All 18 duplicate requests in the controlled run returned verified results, and the frozen bilingual replay matched 24/24 expected outcomes. The [Phase 7.8 report](PHASE_7_8_REPORT.md) records latency, startup, working sets, browser rendering and safety results.

External providers remain disabled. Durable deployment controls, independent review and full claim-level citation validation remain open. The final delivery target remains an installable Capacitor Android APK with a FastAPI HTTPS backend.

## Phase 8.2 · Claim-level evidence verification

The awareness APIs verify reviewed bilingual claims before rendering, then apply the Phase 8.1 citation gate. Unsupported prose falls back to separately verified information or official wording. The frozen bilingual replay preserved required evidence in all 24 cases. See the [Phase 8.2 report](PHASE_8_2_REPORT.md) for measurements and scope limits. External providers remain disabled.

## Phase 8.3 · Legal reference and relationship validation

Both awareness APIs use reviewed SQLite records to verify exact constitutional targets, amendment operations and the role of recorded dates. Historical notes remain citable under the existing provenance gate and removed provisions are withheld from current-text answers. The [Phase 8.3 report](PHASE_8_3_REPORT.md) records 177 passing tests, preserved evidence and routing across all 24 frozen cases, and the measured request and snapshot timings. External providers remain disabled.

## Phase 8.4 · Hallucination detection and safe fallback

Both awareness APIs isolate unsupported claims and conflicting current evidence, preserve independently supported content and its qualifications, and resolve official reference cards against the trusted registry. The [Phase 8.4 report](PHASE_8_4_REPORT.md) records 229 passing tests, preserved evidence and routing in all 24 frozen cases, and separate normal-path and mixed-recovery timings. External providers remain disabled.
