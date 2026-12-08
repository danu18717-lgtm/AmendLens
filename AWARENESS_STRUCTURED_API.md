# Awareness API compatibility and structured response v1.0

| Endpoint | Request | Response |
| --- | --- | --- |
| `POST /api/awareness/explain` | `text` and `language` (`en` or `kn`) | Existing awareness contract, including `answer_text`, evidence, claims, status and timing |
| `POST /api/awareness/structured` | Same input plus optional `history` | Version 1.0 card-oriented contract |
| `POST /api/scenarios` | Existing Scenario Analyzer request | Existing Scenario Analyzer contract |

The structured route is opt-in. Both awareness routes use the same verified search and policy. The internal server-side provider gate applies to both. Public clients use the same FastAPI base URL and should omit internal pilot credentials. The [versioned JSON Schema](data/metadata/awareness-structured-v1.schema.json) and the FastAPI OpenAPI document describe the structured shape.

Both awareness routes infer the reply language from the question. The request's `language` field supplies the fallback when the question has no detectable English or Kannada script. Clients should use the response's `language` for answer text and each evidence item's `language` for its original quotation.

Send up to six previous user questions in chronological order as `history`, each with at most 4,000 characters. Use only questions from the current conversation. The browser keeps separate transcripts in tab memory. The server resolves context per request and uses topic cues and selected user-reported facts for retrieval. Citations still come exclusively from verified corpus records. Immediate-harm routing checks the current question before reading history. A structured API execution error returns HTTP 500 with `detail: awareness_processing_failed`.

## Rendering

1. Resolve `summary_claim_id` in `claims`. Use the ordered `sections` for the full answer, including the first answer section. Render the summary once.
2. Resolve `claim_ids` against `claims` and `evidence_ids` against `evidence`. Claim IDs are scoped to the current response. Claims distinguish deterministic and generated explanation, legal conditions, source labels, navigation guidance, and unavailable information. Generated claim spans use zero-based Unicode code-point offsets with an exclusive end in the linked source excerpt. An official-quotations section displays the canonical source excerpts.
3. Use the typed Article, amendment and statute lists when presenting provision cards. Each group points at the same evidence records. Those records carry document title, provision, amendment, original wording and its language, PDF page range, official URL, verified source version and provenance. Keep source identifiers internal to the client.
4. Use `official_references` indices for reference-only official links. They are separate from evidence and cannot ground claims. For the coverage, clarification and disclaimer sections, render the corresponding top-level values alongside any associated claims. Skip a card when its section is absent.
5. Use the response language and backend-provided section titles for localization. Read the quotation language separately. The evidence remains authoritative in English where official Kannada wording is unavailable. Under generated output, keep the AI explanation label and official wording separate.

Structural validation checks associations, evidence eligibility, section completeness, source spans and the separation of reference-only links. It does not verify that a paraphrase is legally entailed by its citation. The API has no calibrated legal confidence score.

Ask AmendLens uses the structured route with the existing `VITE_API_URL` configuration. Other consumers can continue to use the legacy endpoints. Any cards for next steps contain evidence navigation only. Filing instructions, deadlines, penalties and remedies require independently verified legal support.
