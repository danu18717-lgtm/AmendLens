# Phase 7.2 · Provider-independent awareness backend

Phase 7.2 adds the separate `POST /api/awareness/explain` pilot endpoint. The existing `POST /api/scenarios` and frontend keep their existing contracts. The pilot accepts the same bounded text-and-language request and returns a typed response with the routing status, localized answer text and disclaimer, classifier domain keys where available, exact source excerpts and provenance, Article and amendment references, coverage gaps, clarification, observed token usage and estimated cost when available, and processing time. Provider and model diagnostics are attached internally to the request and are excluded from the public response.

## Routing and deployment

Direct Article and amendment lookups return verified excerpts. Recognized unrelated prompts return no relevant evidence. Incomplete prompts request clarification. Partial evidence returns the source with the gap, and unavailable retrieval has its own status. Recognized family, consumer and cyber issues with no corresponding verified operative text can return unsupported domain. This is conservative routing, not full taxonomy-wide intent classification.

The existing retrieval pipeline now recognizes the English construction “my employer has not paid my salary”. The Phase 7.1 English benchmark case consequently returns `insufficient_verified_evidence`, as does the Kannada counterpart. The Code on Wages archive stays unapproved and no statutory sections were added.

Only evidence-supported, explicitly explanatory requests without recognized action or remedy language can take the model path. That pilot path sends the requested output language and eligible constitutional source IDs, exact excerpts and source languages. It omits raw citizen scenario text, names, uploaded material, chat history and source URLs. The scope is limited to explaining supplied source wording. Raw user text still goes to the existing local retrieval and classification pipeline.

An asynchronous provider protocol supports configurable OpenAI, Anthropic and Gemini adapters. An alternative or local provider can implement the same interface. A deterministic mock is available by explicit test injection. The backend does not install SDKs or load local generative model weights. The request schema is small and provider-independent, and responses must pass local validation. [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Anthropic structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · [Gemini generateContent](https://aistudio.google.com/api-reference/generate-content)

## Configuration

Use process environment variables on the FastAPI host. The Phase 7.2 entries in `.env.example` are commented and contain no credentials. Leave the default configuration in place for deterministic operation. Phase 7.1 proposes the pinned GPT-5.4 mini pilot and Claude Haiku 5.5 as the cost challenger. Current account access and release-model compatibility still need a measured follow-up.

| Variable | Default or use |
| --- | --- |
| `AMENDLENS_LLM_PROVIDER` | `disabled` by default. Also accepts `openai`, `anthropic`, or `gemini` |
| `AMENDLENS_LLM_MODEL` | Explicit model ID for a configured provider |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | Only the selected backend credential is read |
| `AMENDLENS_LLM_ALLOW_BILLABLE` | False. An operator must explicitly enable it after approval |
| `AMENDLENS_LLM_PILOT_TOKEN` | Server-side internal pilot token, compared against `X-AmendLens-Pilot`. The Android client must never carry it |
| `AMENDLENS_LLM_TIMEOUT_SECONDS` | 8 seconds provider deadline |
| `AMENDLENS_LLM_MAX_INPUT_TOKENS`, `AMENDLENS_LLM_MAX_OUTPUT_TOKENS` | 3,500 local envelope estimate and 500 provider output cap |
| `AMENDLENS_LLM_DAILY_TOKENS` | 15,000 per API worker and UTC day |
| `AMENDLENS_LLM_MAX_ATTEMPTS` | 1 by default, at most 3. Retries only on HTTP 429 with an explicit numeric Retry-After under the same deadline and budget |
| `AMENDLENS_LLM_INPUT_USD_PER_MTOK`, `AMENDLENS_LLM_OUTPUT_USD_PER_MTOK` | Optional paired rates for estimated cost. The backend does not infer live prices |

Invalid configuration is logged as a generic deterministic-mode warning. Missing credentials or pilot authorization, timeouts, provider errors, budget exhaustion, refusals and unusable JSON return verified-source fallback where possible. There is no cross-provider retry.

The budget reserves each attempt before sending it and reconciles with provider token counts when both are available. Failed attempts without trustworthy usage keep their reservation. The input bound uses UTF-8 envelope size and fixed overhead as a conservative planning estimate rather than a provider tokenizer. Provider-reported usage is checked again before the answer is returned. The budget is process-local and resets on restart. Use a shared durable quota and provider-side spend controls before any multi-worker or public paid deployment.

## Security and evidence boundaries

Provider URLs are fixed HTTPS endpoints. Redirects and environment proxy discovery are disabled. Credentials go in headers. Response bodies and credentials are excluded from application errors and diagnostic output. Raw provider response size is bounded. No tools or provider retrieval are enabled. The backend treats source text as untrusted data and separates it from the fixed system instructions.

Validated model claims must cite a supplied evidence ID and contain a verbatim span of that excerpt. The backend rejects malformed JSON, duplicates in JSON keys, missing or invented source IDs, invented numeric identifiers detected by the basic guard, links detected by the basic guard, and inconsistent output status and language. The response attaches URLs, page locations, hashes and amendment metadata from the existing retrieval record. Exact quotation and an allowed number are insufficient to prove the claim's meaning, and the basic link and identifier guards are not comprehensive. Claim-level entailment, citation semantics, and production safety evaluation remain pending. Kannada explanations require independent linguistic review. Kannada source text is still unindexed and therefore remains explicitly unavailable as authoritative text.

Provider terms vary by workspace, feature, region and configuration. As documented in Phase 7.1, OpenAI's default API abuse monitoring can retain content up to 30 days with exceptions. Anthropic's published API deletion baseline is within 30 days with exceptions. Gemini unpaid services may use submitted content for product improvement and its Developer API has use and age restrictions. Paid Gemini services have different data-use terms and allow limited monitoring logs. Confirm India availability, retention settings, applicable legal-use terms and budget before any actual external benchmark. [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data) · [Anthropic retention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) · [Gemini terms](https://aistudio.google.com/docs/terms)

## Verification and scope

The 24 Phase 7.1 cases ran against the actual offline retrieval stack with provider calls disabled. FastAPI and the Vite proxy agreed on six stand-alone lookups, eight provider-disabled fallbacks, two partial results, four insufficient-evidence results, two clarifications and two no-relevant-evidence results. The legacy Scenario Analyzer still returned its original unavailable response. Both classifier and semantic retrieval reported ready with 2,381 indexed chunks and the original 0.35 threshold. The first isolated smoke run identified an amendment lookup without a numeric identifier being returned as a general excerpt. The repeated run passed after recognizing the amendment intent on the reviewed result.

The Phase 7.1 grader and provider contract tests use deterministic mock responses. No external provider request, credit purchase, measured LLM comparison, retraining or reindexing took place. Desktop SQLite integrity returned ok, with zero foreign-key violations. ESLint, TypeScript and production build passed.

The final deliverable remains an Android APK with a Capacitor frontend and configurable HTTPS FastAPI backend. Models, the legal corpus and credentials stay on the backend. APK packaging, full Ask integration, Phase 7.3 and Phase 8 have not started.

The complete configured-model backend suite passed all 80 tests. The Phase 7.1 harness accepted all eight deterministic mock explanation outputs using complete evidence fetched from the local retrieval API. These checks establish routing and contract behavior only. No actual provider response quality, latency or cost was measured.
