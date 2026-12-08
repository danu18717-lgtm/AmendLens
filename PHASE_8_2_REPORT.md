# AmendLens · Phase 8.2 Claim-Level Evidence Verification

## Architecture

Both awareness endpoints now inspect individual legal claims before rendering. The verifier reads the verified corpus snapshot and the claim's own selected evidence. Generated prose also requires its full verified quotation in the generation packet. Phase 8.1 remains the final citation integrity gate.

Reviewed English and Kannada renderings are tied to complete source predicates and their conditions. The verifier checks amendment events and dates against reviewed records. It recognizes a limited set of direct conflicts, such as a reversed education duty or a changed age range. A partly supported education claim can be replaced with the complete reviewed explanation. Unmatched prose, unsupported extensions and assertions about current implementation are withheld. Claim outcomes remain internal. The structured response rebuilds its summary and links from surviving supported content.

Article 334A summaries require the cited set of four indexed clauses. The reviewed account retains census publication, delimitation, the duration and continuation provisions, rotation and existing representation. It treats commencement and practical application as separate events. Clarification, evidence-gap and outside-scope responses retain their existing contract.

## Verification

- **131 essential backend tests passed** in 8.15 seconds. Tests cover bilingual adversarial claims, source-qualified fallback, and preservation of an independently supported claim in both formats.
- **24/24 frozen bilingual cases preserved every required evidence ID.** Provider-disabled legacy and structured statuses matched throughout. The same eight mock-generation cases reached the stricter gate and fell back to the provider-disabled pathway. The harness retains their original expected status in the results and reports the fallback separately. Fixture SHA-256 remained `05b11365b77da9f95c880a23a19a080181b4d71e1b8df963a2f3c825e74557c0`.
- Isolated structured claim verification measured **0.13 ms median and 0.65 ms p95** across the 24 local Windows replay cases, below the 10 ms p95 target. The stage timing excludes retrieval, model inference and HTTP.
- Zero external provider calls. The existing classifier, 2,381 evidence chunks and API contracts were preserved.

## Limits

Supported renderings cover a bounded subset of the corpus. Free-form paraphrases, legal implications not expressed in matched predicates, and claims about current real-world conditions can fall back to verified wording. A contradiction label is available for explicit recognized conflicts. The verifier abstains on ambiguous conflicts and does not certify legal applicability or translation accuracy.

The delivery target remains an installable Capacitor Android APK backed by FastAPI over HTTPS.
