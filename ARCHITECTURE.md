# AmendLens architecture

## Phase 1

The React client presents five hash-based destinations in a portrait-first shell. The header, scrollable content and bottom navigation occupy separate grid rows. The conversation uses a scrollable message area and a separate composer row. Safe-area padding and resize handling through VisualViewport help keep controls visible when a software keyboard reduces the viewport. Native dialog sheets provide evidence status and local attachment selection. Only the selected filename is kept during that sheet session. Kannada fonts are bundled with the frontend.

FastAPI receives the current message and language over the existing scenario endpoint. Each message is independent. The client displays submitted text and the actual available service status in memory for the current tab. The endpoint validates input and returns an unavailable status with no evidence. SQLite stores schema metadata and reserved legal records. It has no scenario table. Only theme and language preferences use browser storage.

For future Capacitor integration, Vite builds relative asset URLs into the dist directory, the app uses hash routes, and the backend remains a separate HTTP service. Supply an absolute API origin as VITE_API_URL at build time for a packaged client. Configure AMENDLENS_CORS_ORIGINS for the actual client origin and serve the API over HTTPS. No native shell or APK is included at this stage.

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
