# Phase 6 retrieval checkpoint

This checkpoint adds a retrieval-only FastAPI service and local diagnostic tools. It keeps the Scenario Analyzer and existing classifier contracts separate. The accepted Phase 5.8 desktop commit remains the synchronization base.

## Corpus and indexing

See [the evidence inventory](PHASE_6_EVIDENCE_INVENTORY.md). The service opens a read-only SQLite snapshot, checks verified publisher and edition records, and validates the archived document hashes. The Constitution index retains the stored extraction verbatim as an excerpt, including extraction artifacts. Heading, normalized search terms and parent references stay separate. Evidence includes document version, jurisdiction, page range, official URL, source hash, lifecycle and verification level. Unknown effective dates are null.

The reviewed mapping index admits only verified links with an eligible target. Official links without verified local text appear separately. The Hundredth Amendment has three separately scoped original Act section chunks from Appendix I of the pinned official edition. Schedule table geometry requires the PDF and is not converted into asserted table rows. The bilingual archive has no eligible searchable Kannada wording.

Restart the service after a committed review or archive update to refresh the corpus snapshot. Rebuild the optional vector index against the same snapshot before restart. The vector manifest binds an ordered evidence-ID list, payload hash, exact dimensions, encoder identity and corpus fingerprint. Missing, stale and corrupt vectors fail closed to the lexical path. Index artifacts are ignored by Git.

## API and diagnostics

- `GET /api/retrieval/status` reports lexical availability, semantic status and counts.
- `POST /api/retrieval/search` accepts `text`, `language` (`en` or `kn`), optional `limit` (1–10) and `mode` (`bm25`, `semantic`, `hybrid` or `hybrid_guided`). Text is limited to 4,000 characters. The response reports actual channels used.
- `python -m backend.retrieval_cli inspect "Which amendment introduced Article 21A?" --language en` adds candidate rankings, rejected evidence and rejection reasons. Query text is printed only by this opt-in inspection command.
- `python -m backend.retrieval_cli inventory` reports snapshot counts.
- `python -m backend.retrieval_evaluate --benchmark data/evaluation/retrieval_phase6_v1.json --output results.json` reruns the fixed evaluation file. An explicit `--classifier` or `--embedding` enables the corresponding local model. Keep groups together when adding frozen queries.

The ranker uses BM25, optional exact-cosine FAISS, reciprocal rank fusion with k=60 and an optional bounded classifier tie-breaking contribution capped at 0.001. Identifier and licensed evidence checks take precedence. Candidate rankings are broader than authoritative selection. An exact identifier, recognized constitutional topic or strong heading overlap supplies the selection signal. A semantic similarity score alone cannot certify evidence. The optional classifier can influence order but does not gate a candidate. Ranks and scores describe retrieval behavior, not legal correctness.

The conservative bilingual terminology rules affect only search. Evidence remains in the original indexed language. Clarification is rule-based, and absent statutory coverage and absent relevant evidence use distinct statuses. Live requests use a one-job worker and a 15-second response timeout. Timed-out in-flight inference holds the single slot until it returns. Saturated requests receive 503 with Retry-After.

## Optional local dense installation

BGE-M3 uses local Transformers, a 512-token runtime window, a normalized CLS vector with 1,024 dimensions and FAISS IndexFlatIP. The Windows CPU wheel `faiss-cpu==1.16.1` was verified with real exact search and the persistent-index fixture on Python 3.13. Install it optionally in the application virtual environment only when deploying dense retrieval. The existing classifier uses its original 256-token limit and threshold.

Use the pinned [publisher artifacts](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181). Obtain `pytorch_model.bin`, `config.json`, `tokenizer.json`, `tokenizer_config.json` and `special_tokens_map.json` under a local staging folder. The preparation command validates the publisher SHA-256 and Git metadata, loads tensors with PyTorch's restricted weights-only loader and exports safetensors to a new directory.

```powershell
.venv/Scripts/python.exe -m backend.retrieval_install_bge artifacts/bge-upstream artifacts/models/BAAI-bge-m3
.venv/Scripts/python.exe -m backend.retrieval_cli --embedding artifacts/models/BAAI-bge-m3 build-index
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path artifacts/models/BAAI-bge-m3).Path
.\START_AMENDLENS.bat
```

Keep both upstream and converted artifacts outside Git. The launcher retains its existing checks, and retrieval has its own readiness endpoint.
## Desktop acceptance sequence

Back up the SQLite database before synchronizing. Verify the bundle SHA-256 and its prerequisite commit, then merge with `--ff-only --no-overwrite-ignore` from a clean working tree. Stop only the previous AmendLens processes from their own consoles and start `START_AMENDLENS.bat`. Confirm both ports report the same retrieval status, model 0.1.0 with threshold 0.35, schema 3 and the existing constitutional coverage counts.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/retrieval/status'
Invoke-RestMethod 'http://localhost:5173/api/retrieval/status'
$request = @{text = 'ಅನುಚ್ಛೇದ 21A'; language = 'kn'; limit = 3} | ConvertTo-Json -Compress
$utf8 = [Text.Encoding]::UTF8.GetBytes($request)
Invoke-RestMethod 'http://localhost:5173/api/retrieval/search' -Method Post -Body $utf8 -ContentType 'application/json; charset=utf-8'
```

An English excerpt with the verified source page is expected for this Kannada query. Dense readiness is explicit and requires the matching local model and vector artifacts. Keep legal-source gaps, unreviewed annotations and the Kannada archive extraction limitations visible before any generated-answer work.

## Verified lexical baseline and preservation

The final corpus contains 2,381 chunks from the English Legislative Department edition. These comprise 470 Articles, 876 clauses, 745 subclauses, 179 provisos, 38 explanations, 12 Schedules, one Preamble, 57 reviewed amendment-note and target combinations, and three archived Hundredth Amendment Act sections. The 15 legal catalogue links and 18 official Amendment Act references are reference-only; a reference can coexist with a hash-checked archived excerpt from the consolidated edition. No verified statutory or judgment provisions were available. The index excludes 32 omitted Articles, out-of-scope structural headings, 620 candidate notes and 32 unresolved notes. Five reviewed links target excluded structure or an omitted Article; deduplication can further reduce displayed excerpts.

The benchmark contains 126 scenario pairs (252 queries), including 32 frozen pairs. It is dominated by exact-reference queries. Fourteen frozen pairs are separately written natural-language challenges. The prescribed practical examples are development probes. Proposed relevance judgments, including the Kannada wording, require independent review.

Before the dense index was available, selected frozen Recall@1 was 0.625 English and 0.5625 Kannada with the lexical path. The selected frozen MRR was identical because the eligible expected Article was either first or withheld. The lexical fallback preserved safe abstention but missed many unseen natural-language scenarios. With the dense channel disabled, the hybrid and guided configurations were lexical fallbacks, so their matching ranking results cannot establish the value of semantic retrieval. The observed lexical-only median and p95 were 2.59 and 5.66 ms. Guided lexical fallback measured 38.52 and 48.95 ms with the unchanged classifier. Eight parallel live requests gave one 200 and seven immediate 503 responses, as expected from the single-worker guard.

Live direct and proxied API checks reproduced the Phase 5.8 classifier weakness on English assault. They returned insufficient verified evidence for both assault and both unpaid wage prompts, Article 21 for personal liberty, Article 300A for property, the reviewed 86th Amendment note ahead of Article 21A, and the reviewed 106th Amendment note ahead of Article 330A. The vague English question requested clarification without consulting the classifier. The Kannada sky-colour question produced no relevant evidence. Existing scenario submission retained its unavailable response, health returned schema 3, and constitutional statistics and the 15-entry legal catalogue remained available.

The latest full backend regression run completed with 56 passing tests. The subsequent focused retrieval run passed all six tests, including the real FAISS fixture and rejection of a modified source archive. ESLint, TypeScript and the Vite production build passed. Chrome rendered the existing five-tab navigation and all 15 Explore categories at 320 × 568, 390 × 844 and 1280 × 900 on live HTTP. SQLite integrity returned ok and foreign-key checks returned zero rows on both the desktop source and the writable verification copy. The desktop verification in this checkpoint is a read-only baseline audit. New endpoint tests run from the writable checkout using the actual desktop database snapshot.
