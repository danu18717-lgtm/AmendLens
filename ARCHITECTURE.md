# AmendLens architecture

## Phase 1

The React client presents five hash-based destinations in a portrait-first shell. The header, scrollable content and bottom navigation occupy separate grid rows. The conversation uses a scrollable message area and a separate composer row. Safe-area padding and resize handling through VisualViewport help keep controls visible when a software keyboard reduces the viewport. Native dialog sheets provide evidence status and local attachment selection. Only the selected filename is kept during that sheet session. Kannada fonts are bundled with the frontend.

FastAPI receives the current message and language over the existing scenario endpoint. Each message is independent. The client displays submitted text and the actual available service status in memory for the current tab. The endpoint validates input and returns an unavailable status with no evidence. SQLite stores schema metadata and reserved legal records. It has no scenario table. Only theme and language preferences use browser storage.

Vite builds relative asset URLs into the dist directory, and the app uses hash routes for web and packaged navigation.

## Android delivery and Capacitor compatibility

AmendLens ships as an installable Android APK built with Capacitor. The browser build supports development and testing. The React client and FastAPI backend remain separate services, and the release APK must communicate with a deployed backend.

- Preserve the mobile-first, native-like layout, floating bottom navigation, and responsive English and Kannada interfaces. Verify Android safe areas and keyboard insets with the composer open. Use native back-button behavior that dismisses the active sheet or dialog before navigating back.
- Use Capacitor-compatible microphone capture and system file picking. Request Android permissions when the user invokes the feature, handle denial and cancellation, and keep recording or document access limited to the requested action. Make uploads and their server-side processing explicit to the user.
- Configure the deployed API origin with an absolute HTTPS `VITE_API_URL`. Keep localhost and the Vite proxy confined to development. Configure `AMENDLENS_CORS_ORIGINS` for the packaged client's actual origin. Handle offline and network failure states explicitly, preserve in-progress input where appropriate, and offer retry without implying that a server operation completed.
- Keep XLM-RoBERTa, BGE-M3, FAISS, the legal database, and the future generative AI pipeline on the server. Only consider moving inference on-device after a separate mobile feasibility and privacy evaluation.
- Reserve native shell integration, APK building, and device acceptance testing for the dedicated Android packaging phase.

### API

FastAPI exposes the live contract at /docs and /openapi.json.

| Method | Path | Contract |
|---|---|---|
| GET | /api/health | Status, database schema version and knowledge readiness |
| POST | /api/scenarios | Text (1–4,000 characters after trimming) and language (en or kn). Returns status, language, reason and an empty evidence list at this phase. Invalid inputs return 422. |

The Vite dev server proxies /api. A separate origin can be configured on both ends. Deploy behind a request size limit and rate limiter before exposing citizen input publicly.

## Planned pipeline

Detect language and extract information, classify issues, check sufficiency, and ask focused questions where required. Retrieve official evidence via multilingual embeddings, BM25 and structured relationships, rerank it and pass it to a configurable generator. Independently validate each claim against its cited passage, dates and status, then enforce legal guardrails. Fall back to verified retrieval when generation is unavailable. Keep unverified ingestion versions and user documents out of the authoritative context. Provide administrative review and rollback.

## Phase 2 official document catalog

The additive SQLite migration sets schema version 2 and preserves the Phase 1 scenario contract. GET /api/knowledge exposes verified publisher links, edition dates and names, and last verification date. GET /api/health distinguishes an empty catalog from ingested official documents. Analysis remains unavailable. The frontend shows the live catalog in the Official evidence sheet without receiving stored page content.

On standard startup the backend seeds the bundled reviewed PDFs, with checksum verification and idempotent edition detection. The same ingestion service supports controlled manual imports and HTTPS downloads through registered hosts. Each successful edition transaction stores immutable source metadata, version lineage, PDF properties and page text and geometry. The schema keeps legal interpretation tables separate. Quality flags allow correction in later phases without making legal claims.

## Phase 3 constitutional index

Schema version 3 adds edition-scoped units, original and searchable text, display superscripts, footnotes, extracted amendment mentions, and reviewed scoped links. FastAPI seeds the Phase 2 originals before building the index. A hash of the layout profile, schema and review manifest keys the transactional rebuild. New editions need a verified layout profile.

The extraction reads the stored positioned text spans and original PDF drawing geometry. It separates footers, reconciles overpainted date text, follows article and clause continuity, and retains uncertain footnotes for review. The English source hash and the visible marker candidates constrain the curated review manifest. Public amendment histories are derived from verified change records. The retrieval routes live under /api/constitution and include articles, footnotes, amendment histories, amendments, affected Articles, individual evidence records, Parts and Schedules, and statistics.

Mobile Explore links to the live Article Explorer, Amendment Explorer and timeline. Evidence sheets link directly to official PDF pages. Dates describe the footnotes' recorded effective dates. The current status of provisions and any later legal changes require separate verification. The constitutional index uses English. The official Kannada diglot stays in the source catalog.

## Reviewer workspace

FastAPI serves a separate local reviewer page at /review and token-protected APIs at /api/review. The index records marker coordinates, confidence reason and rule version per footer. An append-only SQLite audit preserves editor, decision and note digest. Rebuilds replay matching decisions transactionally, and the citizen endpoints still read verified changes only.

## Mobile discovery and Act provenance

FastAPI exposes read-only Act directory, discovery, Part and provision endpoints layered over the indexed official edition and the separate reviewed Act source manifest. Identity queries never publish unreviewed provision relationships. The directory and the timeline share a list implementation and a single amendment detail route. The detail view separates the original Act, reviewed footnotes, and wording in the indexed edition. Bookmarks retain a source identifier and route in local storage. The review workspace remains separate.

## Phase 4 legal catalogue

An additive SQLite extension provides legal instrument identity, official source editions, provisions with subsection ancestry and PDF page ranges, and evidence-backed relationships. Editions can point to the existing verified archival ingestion tables. Separate fields track lifecycle and operation. Existing SQLite schema version 3 remains the constitutional compatibility marker used by the Windows launcher.

The public read-only legal API provides paginated title, instrument type and proposed domain filtering with edition-specific details. Search and legal detail screens preserve the English official titles within the bilingual interface. The browser stores bookmarks through the existing reference store.

The future classifier boundary is a Python protocol accepting scenario text and language and returning scores keyed by numeric label ID with explicit taxonomy and model versions. No classifier is registered or invoked and scenario responses retain the existing unavailable contract.

## Phase 5.7 classifier boundary

The optional local classifier reads a hash-pinned model installation once at FastAPI startup. ZIP installation rejects unapproved hashes, path traversal, symlinks, archived case collisions, unknown files and destination replacement. The runtime verifies the embedded manifest against its approved hash and the taxonomy label mapping against the application. Only local Safetensors and tokenizer files load. No remote model code is trusted.

The CPU backend uses the exported 256-token truncation limit and global 0.35 sigmoid threshold. It serializes inference within a process to bound CPU contention and returns scores for the IDs that cross the threshold. No-label outputs take the localized clarification route. Missing or invalid model configuration leaves the constitutional, scenario and evidence endpoints available and makes the classifier endpoint return HTTP 503.

## Phase 6.8 retrieval refinement

The FastAPI retriever keeps original BM25 and dense candidate channels and may add a downweighted semantic reformulation for recognized Kannada concepts. Article headings and reviewed mappings determine evidence identity. The original query is available in developer diagnostics, and source excerpts and provenance come from the existing verified corpus. The Capacitor client remains a separate HTTPS API consumer. Android packaging is reserved for its dedicated phase.

## Phase 7.2 awareness pilot

The separate FastAPI awareness endpoint routes deterministic source lookups and evidence gaps locally. Optional explanation uses a server-configured provider protocol with explicit pilot authorization, fixed HTTPS provider endpoints, a bounded token reservation, structured output checks, and deterministic verified-source fallback. It sends eligible constitutional excerpts and a language choice without forwarding citizen input. The Android client remains a separate configurable HTTPS API consumer. See [the provider architecture report](PHASE_7_2_PROVIDER_ARCHITECTURE.md).

## Phase 7.3 awareness routing

Awareness resolves explicit Article and amendment identities against the verified retrieval snapshot. It checks each comparison target and recognized coverage gap before considering a single-Article explanation. XLM-R supplies domain metadata and a small retrieval ranking signal. English and Kannada templates label indexed wording, reviewed historical relationships and source-page citations. Official reference links have their own `reference_only` field in the API. Kannada labels accompany the original English wording.

Provider packets carry verbatim indexed units and preserve separately indexed qualifications. The backend removes redundant copies where the enclosing unit already contains the exact wording. An oversized qualified packet falls back to deterministic evidence. Providers remain disabled by default. Once authorized, identical in-flight packets can share one request in the worker. Citizen text, credentials and completed answers are absent from the coalescing key and cache. Deployment with paid usage requires a durable shared quota and provider-side spending controls. [Phase 7.3 report](PHASE_7_3_REPORT.md)

## Phase 7.4 evidence-grounded generation

The awareness route decides sufficiency before constructing a provider packet. Server-owned prompts are versioned independently of model IDs. The pilot sends complete eligible source units, exact IDs, the requested language, and required citations. Comparison and amendment explanations require a separate server toggle. The local scenario preparation layer emits only closed issue labels, which remain on the server. Partial evidence and women's reservation timing use deterministic source context.

The backend validates JSON, language, source membership, exact quotations, required conditions and preliminary legal identifiers before publishing a marked AI explanation. Original excerpts appear separately. Provider failures return the verified-source answer. Configured external attempts reserve tokens, request count and estimated spend against a worker-local UTC-day quota. Durable shared reservations and provider-side spending controls are deployment requirements. Claim entailment remains Phase 8 work. [Phase 7.4 report](PHASE_7_4_REPORT.md)

## Phase 7.5 bilingual citizen explanations

The awareness endpoint prepares a single local query using versioned terminology and a bounded alias list. It preserves the selected language and retains the original input for safety checks. The classifier and retrieval run once. A reusable bilingual formatter uses verified amendment operation notes, edition-scoped linked provisions and whole-predicate patterns to prepare plain-language explanations. Unrecognized wording stays available as official evidence. Article 334A conditions and effective dates keep their separate provenance.

`answer_text` contains citizen-facing prose. Official wording, source IDs, URLs, source hashes and recorded dates are in `evidence`. The legacy Scenario Analyzer remains separate. The installable Android client will consume the same FastAPI contract over HTTPS. [Phase 7.5 report](PHASE_7_5_REPORT.md)

## Phase 7.6 structured response projection

`POST /api/awareness/structured` applies the same single retrieval and evidence routing path as `/api/awareness/explain`. The presenter retains evidence IDs while composing bilingual prose, then projects only applicable sections and a summary pointer. Claims and official wording have separate canonical records. Citation links, source versions, statutory groupings, qualification notices and supported source-navigation actions are typed. Reference-only documents stay in a separate list. The legacy awareness and Scenario Analyzer routes retain their response shape. [Structured API contract](AWARENESS_STRUCTURED_API.md)

No new client code consumes this endpoint yet. The eventual Capacitor APK uses the existing mobile design and configurable FastAPI HTTPS origin, with retrieval and generation remaining on the server.
