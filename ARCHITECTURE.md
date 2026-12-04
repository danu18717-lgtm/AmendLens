# AmendLens architecture

## Phase 1

The Vite React client sends ephemeral scenario text to FastAPI. The endpoint validates input and returns a typed unavailable status with no evidence. The client shows the actual status and leaves the input editable. SQLite stores schema metadata and reserved legal records. It has no scenario table. Theme and language preferences are local to the browser.

### API

FastAPI exposes the live contract at /docs and /openapi.json.

| Method | Path | Contract |
|---|---|---|
| GET | /api/health | Status, database schema version and knowledge readiness |
| POST | /api/scenarios | Text (1–4,000 characters after trimming) and language (en or kn). Returns status, language, reason and an empty evidence list at this phase. Invalid inputs return 422. |

The Vite dev server proxies /api. A separate origin can be configured on both ends. Deploy behind a request size limit and rate limiter before exposing citizen input publicly.

## Planned pipeline

Detect language and extract information, classify issues, check sufficiency, and ask focused questions where required. Retrieve official evidence via multilingual embeddings, BM25 and structured relationships, rerank it and pass it to a configurable generator. Independently validate each claim against its cited passage, dates and status, then enforce legal guardrails. Fall back to verified retrieval when generation is unavailable. Keep unverified ingestion versions and user documents out of the authoritative context. Provide administrative review and rollback.
