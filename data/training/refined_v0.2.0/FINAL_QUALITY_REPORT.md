# Refined dataset quality report

The separate v0.2.0-compatible refined candidate release contains 2,000 records across 1,000 bilingual groups, evenly split by language. The original release at 7c68ac4 remains unchanged. Every record remains pending review. No independent legal, semantic or native Kannada certification is claimed.

All 90 original annotation items have proposals, including 22 marked as language or translation issues. The remaining queue contains those 90 items and the additional public-versus-private records question. Four wording edits preserve the source facts and are logged. The two uncertain labels have zero supervision positions and remain unknown. No candidate replacements from the diversity audit were applied. Single-domain records increased from 1,120 to 1,122, three-domain records decreased from 200 to 198, and two-domain records stayed at 480. The other categories were unchanged.

The cumulative automated validator reported zero structural errors, exact duplicate flags or standard lexical near-duplicate flags. All 100 out-of-scope rows retain fully supervised zero targets and all 60 clarification-required rows retain null targets and masks. The family crosswalk is consistent with both exports. The split audit validated disjoint families, 14-domain coverage, bilingual balance and the sensitive lexical screen. Structural checks supplement focused textual audits. They do not establish that every positive label, bilingual rendering or semantic distinction has been manually or independently adjudicated.

Record-level before-and-after tracking is supplied for all changed rows. The original taxonomy and baseline audit are incorporated into the review package as references. The release manifest pins all package artifacts. Training and Phase 5 remain gated on review and authorization.

The package copies of dataset_audit.py and dataset_audit_final.json document the original candidate release. The original executable audit remains in data/training; the copied audit is retained as a reference. The refined distribution and split metrics report this release.
