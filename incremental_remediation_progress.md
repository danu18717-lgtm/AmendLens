# Incremental remediation

Deployment remains on hold. The held-out evaluation describes the frozen `ba779d7` checkpoint only.

## Priority 1 — Retrieval and context

- `retrieval.py`, `retrieval_terms.py`, `conversation.py`, and `awareness_routing.py` now connect unauthorized account access to the indexed IT Act Sections 43 and 66, retain account and impersonation context in follow-ups, expand Kannada and Kanglish cues, and keep directly anchored evidence when another requested domain lacks coverage.
- Focused integration tests in `test_final_knowledge_integration.py` passed (12), and focused retrieval tests passed (9) with the native FAISS fixture excluded. Two development and two validation cyber follow-ups retained context and retrieved evidence in a BM25 spot check.
- This does not close every cross-domain or multilingual retrieval gap. Next step is clarification for requests that lack material facts.
