# AmendLens project specification

Elite12 – Constitutional Amendment Explorer is an advanced academic LegalTech project for Indian citizens. Its main entry point accepts scenarios in English or Kannada and ultimately grounds applicable guidance in the Constitution, constitutional amendments, legislation and judgments. Users should be able to start with ordinary language and continue a conversation when details are missing.

The citizen modules are Home, Scenario Analyzer, Ask AmendLens, Article Explorer, Amendment Explorer, Amendment Timeline, Law Explorer, Judgment Explorer, Document Analyzer, History and Settings. Voice and uploads supplement typed scenarios. Knowledge administration is a separate protected interface.

Production answers should include only relevant sections: situation, issues, Articles and original text, footnoted amendment history, legislation, applicable judgments, next steps, limitations, official sources and an educational disclaimer. Preserve official wording and citations across languages. Distinguish constitutional, statutory, judicial and procedural information. Avoid unsupported advice, guesses about commencement, partisan judgments and guaranteed outcomes. Handle urgency using verified resources. Treat uploads as private, untrusted material.

AmendLens is a portrait-first application with a 390 × 844 px reference and support for 320–480 px phone widths. Its five primary destinations are Home, Explore, Ask AI, History and Settings. Explore groups constitutional Articles, amendments, the timeline, laws and judgments, with access to the Document Analyzer. The desktop experience follows the same navigation and has a 390 × 844 px mobile preview when space permits.

Phase 1 delivers bilingual scenario intake, a session-only conversation view of submitted messages and actual service status, accessible bottom navigation, evidence sheets and a typed API backed by an empty legal schema. The mobile composer supports local document selection without uploading files. Real contextual follow-ups, voice, document analysis and official evidence require later phases. Legal output requires verified evidence, retrieval and validation in later phases. See [implementation plan](IMPLEMENTATION_PLAN.md) and [dataset plan](DATASET_PLAN.md).

## Phase 3.2 citizen knowledge directory

Explore organizes constitutional materials, Indian legal sources, and learning resources. Mobile navigation is a five-destination floating capsule. Amendment Act identity, original Act documents, and reviewed constitutional mappings have separate source records. The app keeps saved references on the current device.

## Phase 4 legal knowledge

Explore progressively adds verified Indian legal sources across the 14 proposed domains. Users can search the catalogue, open evidence from the original publisher and save references. The interface distinguishes verified publisher references, reviewed archival documents and individually reviewed text. The versioned taxonomy and external inference protocol support a future classifier integration. Corpus retrieval and legal guidance remain subject to separate phases.
