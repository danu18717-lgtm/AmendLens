# Incremental remediation

Deployment remains on hold. The held-out evaluation describes the frozen `ba779d7` checkpoint only.

## Priority 1 — Retrieval and context

- `retrieval.py`, `retrieval_terms.py`, `conversation.py`, and `awareness_routing.py` now connect unauthorized account access to the indexed IT Act Sections 43 and 66, retain account and impersonation context in follow-ups, expand Kannada and Kanglish cues, and keep directly anchored evidence when another requested domain lacks coverage.
- Focused integration tests in `test_final_knowledge_integration.py` passed (12), and focused retrieval tests passed (9) with the native FAISS fixture excluded. Two development and two validation cyber follow-ups retained context and retrieved evidence in a BM25 spot check.
- This does not close every cross-domain or multilingual retrieval gap. Next step is clarification for requests that lack material facts.

## Priority 2 — Targeted clarification

- `retrieval.py` asks for facts when a user invites a clarifying question, supplies an underspecified procedural request, or uses a bare term with materially different meanings. `awareness.py` preserves the server-authored question and bypasses provider query rewriting on this path.
- `test_retrieval.py` regression cases distinguish incomplete requests from an answerable legal question. The focused retrieval and awareness tests passed (15). All six sampled development and validation ambiguity records returned a question.
- Fact-sensitive ambiguity with rich or unusual phrasing still has limited coverage. Next step is preventing unsupported legal conclusions in generated prose.
