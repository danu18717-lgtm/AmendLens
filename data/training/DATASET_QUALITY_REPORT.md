# AmendLens bilingual pilot quality report

## Automated checks

The validator checked 200 records in 100 new bilingual groups and compared their same-language text against 158 embedded seed records. It reported zero structural errors, zero exact normalized cross-group duplicates, and zero lexical near-duplicate flags. Near-duplicate screening uses character 4-gram Dice similarity at 0.70 after Unicode normalization and case folding. It catches close wording and can miss paraphrases with different words. The script also validated consistent pair metadata, 14-position numeric targets, masks, disposition flags, pending status, four single-domain groups per label, and 100 records per language. It checked Kannada script presence. A script check does not establish linguistic quality or translation equivalence.

Eight deliberate corruptions were rejected in memory. They covered duplicate identifiers, incorrect vectors, invalid masks, out-of-range labels, duplicate text, unsupported language, inconsistent status flags, and inconsistent family IDs. Replacing pending review status with approved was also rejected.

| ID | Canonical key | Pilot label occurrences |
| ---: | --- | ---: |
| 0 | constitutional_rights | 16 |
| 1 | criminal_law | 26 |
| 2 | civil_law | 16 |
| 3 | consumer_protection | 20 |
| 4 | employment_labour | 20 |
| 5 | family_marriage | 18 |
| 6 | property_land | 24 |
| 7 | cybercrime_privacy | 20 |
| 8 | education_law | 18 |
| 9 | environmental_law | 18 |
| 10 | banking_finance | 20 |
| 11 | motor_vehicles_traffic | 12 |
| 12 | administrative_law | 28 |
| 13 | legal_aid | 28 |

Single-domain coverage is balanced. The multi-label pilot includes administrative and legal-aid issues more often than motor-vehicle issues. Review diversity across combinations and effects of that imbalance before extending the dataset.

## Seed annotation audit

The original seed labels and text remain unchanged. These are questions for independent adjudication, rather than proposed automatic relabels.

| Seed | Review concern |
| --- | --- |
| domain-7-4 | Threatening app messages support a digital-harassment interpretation. Clarify when alleged threatening conduct merits Criminal Law without a stated criminal reporting or procedure question. |
| domain-7-5 | The fake website clearly supports Cybercrime. Decide whether an inferred offence alone is sufficient for Criminal Law or whether the scenario must distinctly raise criminal conduct or procedure. |
| domain-6-5 | Land acquisition supports Property and Land Law. Clarify when a question about acquisition procedure independently triggers Government Services and Administrative Law. |
| domain-11-2 | Driving licence renewal points to Motor Vehicles and Traffic Law. Confirm the boundary between an ordinary specialised process and a distinct administrative review request. |
| domain-13-4 | A review of a legal aid refusal supports Legal Aid. Clarify when a statutory public authority's review procedure also merits Administrative Law. |
| overlap-4 | Review whether the facts support a constitutional equality issue, given that classification should follow the stated challenge without assuming unlawful discrimination. |
| clarify-2 | ID 10 is a supported observation while ID 7 is unresolved. The pilot masks all targets for this disposition. Any eventual seed importer must avoid converting this partial annotation into a supervised target. |

## Scenario-family review

The following semantic relationships need explicit pedigree when original seeds are exported. The groups in this list share issues or fact patterns even when the lexical screen found no matches. Crosswalk review should assign the seed and pilot family consistently before computing any split.

| Seed | Related pilot group | Suggested review action |
| --- | --- | --- |
| domain-0-3 | pilot-003, pilot-058 | Keep public-speech restrictions together or retain only the strongest distinct examples. |
| domain-1-2 | pilot-006 | Group the criminal-witness summons variations. |
| domain-5-1 | pilot-021 | Group child custody variations. |
| domain-6-3, domain-6-4 | pilot-025, pilot-028 | Check whether the deed and boundary stories are different enough to retain in the same family. |
| domain-7-1, domain-7-3 | pilot-029, pilot-031, pilot-061 | Group unauthorised access separately from impersonation. Tie together the impersonation variants that add criminal reporting. |
| domain-8-1 | pilot-035 | Group the basic school admission variants. |
| domain-11-2, domain-11-3 | pilot-047, pilot-046 | Group licence renewal separately from registration transfer. |
| domain-13-1, domain-13-2, domain-13-5 | pilot-053, pilot-054 | Preserve the local legal-aid access and Kannada assistance distinctions while reviewing related variants. |
| overlap-1 | pilot-077, pilot-083 | Group phishing and bank-reversal variants. |
| overlap-3 | pilot-073, pilot-089 | Group succession and land title stories. |
| overlap-5, overlap-6 | pilot-072, pilot-070 | Review issue-based families even where the employment facts differ. |

Pilot cases 078 and 081 require particular care over when a public information dispute supports an independent administrative label. Pilot cases 068 and 091 merit review of whether separate issues occur naturally enough in a single account. Four-domain examples are useful review cases but too few to assess broader representation. Neither the lexical screen nor this drafting audit replaces a Kannada reviewer, a second legal reviewer, or a semantic leakage review.
