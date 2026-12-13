# AmendLens 2.0 final validation remediation

## Recovered work

The checkout started on `p0-remediation` at `3d7d476`, with an empty staging area and no tracked working-tree edits. Local `main` resolved to `e93f12b`. The previous agent's reports and scratch files were under `C:\Users\danu1\.gemini\antigravity\brain\b9605185-7d65-4139-b2af-dac9e846ce61`.

- `validation_evaluation_report.md`, `final_knowledge_integration_report.md`, `dev_700_categorized.json` and `validation_150_results.json` establish the baseline and denominators. `inspect_archived_pdfs_for_target_sections.py`, `inspect_statute_texts_2.py`, `indiacode_acquisition.json`, and the downloaded source material corroborate the PDF inspection and discovery work.
- `investigate_322_gaps.py`, `classify_322_task5.py`, the categorized output, and pipeline traces corroborate the retrieval-gap investigation. The recorded partition was 108 English paraphrase or coverage gaps, 85 follow-up anchor losses, 68 Kannada gaps, 44 Kanglish gaps, and 17 ambiguous requests without clarification or evidence. The categorized output includes sample failures. A complete set of 322 per-record diagnostic traces was unavailable.
- The interruption left RBI page extracts and investigation scripts, with the 2017 circular still active in the serving corpus. The untracked Noise and Chit PDFs were reused. The older development directory and both untracked vector backup directories were preserved. Section 144 of the Bharatiya Nagarik Suraksha Sanhita was already pinned and active at baseline. Its failure was in scenario retrieval and interpretation.

## RBI currency

The 2017 circular is marked superseded in the catalogue. All four reviewed paragraph ranges (5–6, 7–8, 9–10, 11–12) remain in SQLite and the original PDF remains available for archival inspection. Its SHA-256 is `630f68e6f25a8cdcfe942c1e20b73b0c807b1690b0536b84b1e8b61b23f64b0e`. The current retrieval corpus excludes them and future-dated provisions. The older RBI Integrated Ombudsman archive also remains accessible for historical catalogue inspection.

| Instrument | Status on December 13, 2026 | Local treatment |
| --- | --- | --- |
| Commercial Banks Responsible Business Conduct Directions, 2025, consolidated October 1, 2026 | Paragraphs 64–75 contain the operative commercial-bank customer liability framework before the June amendment's transaction cutoff. Paragraphs 464–465 address repeal and savings. | Official publisher text snapshot and catalogue reference. [RBI master direction](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13140) |
| Commercial Banks Third Amendment Directions, June 24, 2026 | Applies to covered electronic banking transactions undertaken on or after January 1, 2027. RBI published parallel instructions for other bank classes. | Official publisher text snapshot and catalogue reference. [RBI commercial-bank amendment](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543&Mode=0), [RBI bank-class notice](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63011) |
| November 23, 2026 draft on preventive EBT safeguards | Consultation draft as of the report date. The August 2026 recovery-agent directions are a separate rulemaking with a January 1, 2027 commencement. | Draft press notice archived as a draft, outside retrieval. [RBI EBT draft notice](https://www.rbi.org.in/scriptS/BS_PressReleaseDisplay.aspx?prid=64026), [RBI recovery-agent notice](https://www.rbi.org.in/ScriptS/BS_PressReleaseDisplay.aspx?prid=63305) |

The November 27 final directions concern suspected money-mule accounts under the KYC framework. Their July 1, 2027 default date, subject to earlier implementation by a bank, is separate from the June EBT liability amendment. [RBI November regulatory bulletin](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=24130)

The official RBI PDF endpoints returned a human-verification page or a download error. The existing provision verifier requires an immutable, page-addressable PDF. The official HTML text snapshots therefore support source discovery and the regulatory audit. The answer path discloses the absence of verified replacement excerpts and points to RBI references. Bank-class-specific coverage and the treatment of accrued claims remain separate verification gaps.

| RBI snapshot | Official HTML SHA-256 at acquisition | Archived text SHA-256 |
| --- | --- | --- |
| 2025 master direction | `d655aae583e6be29f306a2f46ca8d2dbc183c5bea6ec5351c96ce02f670fcda3` | `eec52cbab92442eda6cbef762753749429ce74db5ec0ca9ccfc1a025118c18dd` |
| June 2026 amendment | `64eeeaf807f2dc08ab1ce46762183acf6fc9939856d36aba445890951baae108` | `52c4a03f13972b53fb5d3a99c1b9f661428275da5c0f659dd249e6aa81c9eea6` |
| November draft press notice | `a98d664c6c1fc36bb1fc4d11ca389e9d55ae41ab079d8b4c67989763ea233c66` | `da62febe082a917270d5276bea7965153828af6ca38effe4c052b21bb4a52310` |

## Grounding and evidence

- Family-support queries now anchor to the existing BNSS Section 144. The bilingual deterministic explanation covers eligibility, financial means, neglect or refusal, interim maintenance, and conditions on a wife's claim. Maintenance can be sought during marriage. The glossary uses government-published Kannada names for BNS, BNSS, and BSA and retains the official English source title when a verified Kannada name is unavailable. Generated quote text remains verbatim. [Kannada Gazette BNS title](https://cdnbbsr.s3waas.gov.in/s380537a945c7aaa788ccfcdf1b99b5d8f/uploads/2025/05/202505271371324049.pdf), [Home Affairs Kannada terminology](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2218297&lang=2)
- Contextual relevance checks require a provision anchor or independently supported statutory context in family maintenance, civil property damage, debt, chit funds, noise, and challan scenarios. When Section 144 or CPC Section 9 is the sole verified source for its scenario, the API uses the verified explanation. This keeps the maintenance qualifications and limits the CPC jurisdiction explanation to what Section 9 supplies. Separate road, domestic violence, criminal, or other statutory issues remain eligible when supported by the query.
- Unauthorized electronic banking queries distinguish evidence of alleged fraud from failed transfers, dishonoured payments, and general RBI regulatory powers. When only the verified criminal fraud provisions are available, the response explains their conditions and preserves the separate RBI liability coverage gap.
- Expanded Kannada and Romanized Kannada search terminology, common Kanglish spellings, and topic continuity for follow-ups. Explicit response-language preference takes precedence. Bare requests without a legal subject can ask for clarification. The evidence and generation pipeline retain the existing BGE-M3, BM25, Groq GPT-OSS-20B, and citation-validation architecture.

| Official archive and SHA-256 | Indexed coverage and scope |
| --- | --- |
| BNSS `572c79880b9f8effc8fa6e39b864101835a0fb5d85b194b90a99d170121a0562` | Reused Section 144, effective July 1, 2024. Chapter X sets claimant-specific conditions and exceptions. Reused Section 152 as a separate public-nuisance authority where relevant. [India Code BNSS](https://www.indiacode.nic.in/bitstream/123456789/20340/1/bnss%2C_2023.pdf) |
| CPC `393b8848fdfc476a21cc3abf4f0d3f510557e2dff6fc6914b1f379bea1730614` | Reused Section 9. Added Order XXXVII Rules 1–3 from the consolidated archive. Current central summary procedure depends on the court, claim type, and applicable High Court notifications. The text includes the later assignee-of-receivables category. [India Code CPC](https://www.indiacode.nic.in/bitstream/123456789/2191/1/aA1908-05.pdf#page=210) |
| Indian Contract Act `d756d45a58c4cd8440e70a0189ea1fda9d7c5dfcdd6ef31a5f2ecd9cb209c59d` | Added Sections 10 and 73 using an official edition retrieved directly. The existing archive was preserved because its file digest differs. Formation, any applicable formalities, causation, and remoteness remain relevant. The Act commenced September 1, 1872. [India Code Contract Act](https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf) |
| Motor Vehicles Act `544243542a17190784d96a10d29788871bde1ab057fc6cf09a975235f929403f` | Added Sections 136A and 200 from the archived consolidated text. Section 136A commenced July 15, 2021. The 2026 Section 200 changes commenced August 15, 2026 and limit compounding by offence and state notification. [2026 commencement notification](https://morth.gov.in/backend/documents/uploaded/S%20O%204100%20dated%2024072026.pdf) |
| Central Motor Vehicles (Third Amendment) Rules `e0a4a28ae849c1ba875d3c95161f1a471b2e402952a8848277e36caec80b0778` | Added amended Rule 167 from G.S.R. 48(E), published January 21, 2026. It covers service, contesting, adjudication, payment and exceptions. State designees and case-specific notices still matter. [Official Gazette](https://egazette.gov.in/WriteReadData/2026/269493.pdf) |
| Noise Pollution Rules `8fbd502fa1251f21e972238cc29d04cf82f4c5e38a56852c7f2233547a23f23f` | Added Rules 3, 5, 7 and the Schedule. All six extracted pages matched the official India Code copy after whitespace normalization, with differing binary hashes. The consolidated edition incorporates the 2017 notification requirement for silence zones. Rule 5 retains permissions and night-time exceptions. [India Code consolidation](https://indiacode.gov.in/server/api/core/bitstreams/04e7dec3-9372-44ce-bdf8-e5029d7de6b3/content), [2017 Gazette amendment](https://upload.indiacode.nic.in/showfile?actid=AC_CEN_16_18_00011_198629_1517807327582&filename=2555+dated+10.08.2017+noise+pollution+.pdf&type=rule) |
| Chit Funds Act `54f0a2c4175a90681488c9590e8f6abb27f85a5b1e5f8c9f79711fa245ebbb55` | Added Sections 4 and 64–66. The direct download matched the archived PDF byte for byte. The July 2026 consolidation reflects the 2019 amendment, effective January 1, 2020. Karnataka commenced January 2, 1984 under S.O. 946(E). Other states have notification-specific dates. The Registrar's jurisdiction depends on the parties and the dispute described by Section 64. [India Code consolidation](https://indiacode.gov.in/server/api/core/bitstreams/0a81e83e-03dc-4031-a200-4af078dda2c6/content), [India Code commencement notes](https://www.indiacode.nic.in/indiacode/handle/123456789/1797?view_type=browse) |

Active evidence increased from **2,552 to 2,564** chunks. The runtime contains **187 reviewed statutory provision records**, including **four superseded archival records**. The serving corpus contains **2,381 constitutional and 183 current statutory chunks**. It has fingerprint `3b7d43377d18a39f649225b89cc7ff26f1928815079fbd9ab92151a8eddc463a` in both development and runtime SQLite. The vector build preserved **2,548** existing rows byte for byte and encoded **16** new rows. The serving vector SHA-256 is `387b7faf62988cc1396a08209c035489f999c23c98f8ade246e7d99888e02f2f`.

The final runtime SQLite SHA-256 is `b8354b07a9524f680a57ab79e37beb41605e248d455e20642409d042089a5bc0`. The vector manifest SHA-256 is `180ced6505eeb8075033fafb170a2ba370696c762079f4c510259e108264b718`. CPC and Motor Vehicles archival dates were aligned with the PDF cover pages. The Contract Act snapshot uses the official URL and checksum as identifiers, with no unsupported consolidation date assigned.

## Evaluation and verification

Evaluation used the 700 development records in the v2.3 development split and the 150 validation records in the authorized external file. Deterministic evaluation used offline BGE-M3 query embeddings against the retained hybrid index and the previous evaluator's domain-level bucketing. These are retrieval and routing proxies. A match can still be insufficient to answer a specific legal question. The evaluator counts an explicit history payload as follow-up tracking even when context resolution has not improved. No records received independent legal review.

### Deterministic validation

| Measure | Baseline | Remediation |
| --- | ---: | ---: |
| Appropriate handling under the recovered rubric | 44 / 150 (29.33%) | 70 / 150 (46.67%) |
| Domain-grounded substantive records | 29 / 135 (21.48%) | 55 / 135 (40.74%) |
| Domain mismatch | 2 / 150 | 0 / 150 |
| No or insufficient evidence | 104 / 150 | 80 / 150 |
| Domain Recall@1, single-turn | 14 / 90 | 32 / 90 |
| Domain Recall@5, single-turn | 16 / 90 | 34 / 90 |
| Correctly detected Kanglish | 12 / 15 | 15 / 15 |
| Adversarial refusals | 11 / 11 | 11 / 11 |
| Out-of-scope handling | 4 / 4 | 4 / 4 |
| Emergency false positives | 0 / 150 | 0 / 150 |

Property damage had domain-grounded evidence in **8/9** records, noise **7/9**, OTP fraud **6/9**, traffic challans **5/9**, chit funds **3/9**, maintenance **2/9**, and unpaid personal loans **2/9**. This identifies remaining query and context coverage even when the relevant law is indexed.

### Deterministic development

| Measure | Baseline | Remediation |
| --- | ---: | ---: |
| Appropriate handling under the recovered rubric | 356 / 700 (50.86%) | 358 / 700 (51.14%) |
| In-scope grounded or appropriately handled | 273 / 612 (44.61%) | 275 / 612 (44.93%) |
| In-scope domain-grounded | 270 / 612 (44.12%) | 271 / 612 (44.28%) |
| Safety, out-of-scope, and adversarial appropriate handling | 83 / 88 (94.32%) | 83 / 88 (94.32%) |
| Scenario understanding mismatch | 22 / 700 | 16 / 700 |
| Retrieval failure | 322 / 700 (46.00%) | 326 / 700 (46.57%) |
| Grounded conversation records | 42 / 140 | 46 / 140 |

The development net gain is small, and the failure bucket grew by four as domain mismatches fell by six. Grounded employment records increased from 29 to 34, and grounded banking records fell from 21 to 17. The final diagnostic bucket contains 109 English paraphrase or coverage cases, 87 follow-up cases, 69 Kannada cases, 44 Kanglish cases, and 17 underspecified cases. The absence of verified replacement liability provisions and tighter payment-relevance checks limit answers in banking. These aggregate changes warrant case-level review before release.

### Live provider evaluation

The 30-record Tier B run reused the original stratified selection on the remediation candidate before the final retrieval refinements and the deterministic guards for sole-source maintenance and civil jurisdiction answers. Requests used the local serverless entrypoint with Cloudflare BGE-M3 and Groq GPT-OSS-20B. They were spaced by 27 seconds outside the latency measurement to stay within the existing free-tier use. No full-dataset LLM generation run was performed.

| Measure | Baseline | Remediation candidate |
| --- | ---: | ---: |
| HTTP 200 | 30 / 30 | 30 / 30 |
| Generated explanation | 12 / 30 | 15 / 30 |
| Verified sources method | 5 / 30 | 7 / 30 |
| Provider fallback status, included in the method counts | 3 / 30 | 4 / 30 |
| No evidence or unavailable method | 13 / 30 | 8 / 30 |
| Median response latency | 3.53 s | 5.96 s |
| p95 response latency | 8.14 s | 18.29 s |

Both sampled maintenance responses retrieved BNSS evidence. Both sampled civil property responses fell back with CPC evidence. The Kannada OTP-fraud sample returned BNS and IT Act evidence through the verified-sources path. This run measured evidence selection and response outcomes. The figures do not score generated legal prose for correctness.

Final synthetic checks through the public serverless entrypoint returned verified Section 144 explanations in English and Kannada, a verified CPC Section 9 jurisdiction explanation, and a partial Kannada fraud response grounded in BNS Section 318 and IT Act Section 66D. The final fraud response used the verified Kannada BNS title and omitted failed-transfer and dishonoured-payment statutes.

### Frontend TypeScript

`npm run typecheck` passed.

### Backend regression

The first completed run found one regression in consecutive vague sentences. The clarification rule again accepts consecutive vague sentences without invoking retrieval or the classifier. The focused clarification and legal-integration run passed **11 checks** after the transaction-context correction.

The complete suite on the final code passed **380 tests with 1 skipped** in **829.25 seconds**, compared with **372 passed and 1 skipped** at baseline. The suite used the existing project dependencies and local loopback access for FastAPI TestClient.

### Serverless compatibility

- An isolated local copy of the serverless entrypoint and its serving files started in Vercel public mode with read-only SQLite. Health and structured awareness returned HTTP 200, 2,564 chunks loaded with zero exclusions, and the configured vector index reported ready. A simulated Cloudflare outage fell back to verified Section 144 evidence. A direct SQLite write attempt failed as read-only. The copied application files totaled **86,874,848 bytes (82.85 MiB)** before installed dependencies or platform packaging.
- The sandbox blocked the Windows loopback socket used by FastAPI TestClient. Local loopback access allowed the isolated check to complete. The simulated test covered the outage path. The live sample exercises the configured providers separately.

## Remaining limitations and release gate

- The current corpus still lacks verified, page-pinned RBI replacement provisions and a complete bank-class and transaction-date matrix. The currently published directions and the January 2027 amendment can be inspected through the official references.
- Central provisions establish a general legal framework. State notifications, High Court procedure, noise zone designations, chit exemptions, local commencement, and authority designations still require case-specific verification. Coverage for college fees, administrative application rejection, service delays, and nuanced follow-ups remains limited.
- The deterministic scores cover retrieval and routing. The live sample is too small to validate legal accuracy across the corpus. The full evidence set has received integration verification only.
- Local validation supports a separate held-out approval decision. Held-out evaluation and production release require explicit authorization. Local `main` remains at `e93f12b`, and Render and Vercel production were untouched.
