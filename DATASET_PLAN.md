# Dataset plan

## Authoritative corpus

Collect official versions from the Legislative Department, India Code, Supreme Court of India, Gazette of India, NALSA and relevant government departments. Review origin, version, jurisdiction, current status and access terms before approval. Record document ID, title, publisher, URL, publication date, effective date, version, retrieval date, SHA-256, verification and supersession. Preserve original text and page or paragraph references.

Review amendment footnote mappings against the source page and provision, accounting for reused numbering, clause anchors and cross-page text. Record uncertain mappings for review. Keep enactment and commencement separate. Judgments need relevance, jurisdiction and status review. Production retrieval must use approved records and versions.

Seed coverage incrementally across fundamental rights, education, labour, property, consumer protection, digital fraud, women, children, family law, criminal law and detention, public services, equality, representation and environment. This corpus is curated.

## ML and evaluation data

Maintain scenario ID, text, en/kn language, labels, provenance, review status and scenario group. Keep paraphrases and translations together across splits. Validate labels, deduplicate and audit class and language balance. Keep synthetic examples separate from legal evidence. Measure precision, recall, micro and macro F1, per-class results, Hamming loss and latency, including language breakdowns. Measure Recall@K, Precision@K, MRR, evidence coverage, citation correctness and latency against keyword and semantic baselines. Use independently reviewed direct questions, scenarios and adversarial inputs.
