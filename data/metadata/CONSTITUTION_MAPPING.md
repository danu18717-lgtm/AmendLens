# Phase 3 extraction and mapping verification

The extractor used PDF pages 32–381 of the pinned, verified 10 September 2026 Legislative Department edition. Contents and appendices were outside this structural pass. Article numbers include omitted or historical placeholders printed in the consolidated volume. This is an extraction count, not a legal count of currently operative Articles.

| Metric | Measured |
|---|---:|
| Extracted Article records | 502 |
| Clauses / subclauses | 876 / 541 |
| Parts / Chapters / Schedules | 25 / 22 / 12 |
| Provisos / explanations | 179 / 38 |
| Footnote blocks or fragments detected | 704 |
| Explicit amendment references automatically extracted | 480 |
| Unique amendment numbers in those references | 101 |
| Reviewed footnotes / verified target links | 21 / 24 |
| Unique amendment numbers in public reviewed history | 11 |
| Unreviewed single-target candidates | 643 |
| Unresolved footnotes | 40 |
| Repeated structure keys detected / persisted duplicates | 11 / 0 |

The 24 links include distinct scoped targets when one reviewed footnote applies to more than one clause. Automated candidates are excluded from public amendment histories. The 643 candidates and 40 unresolved notes remain in the index for review. No percentage of legal accuracy or footnote recall has been measured. See the [machine-readable statistics](constitution-index-statistics.json).

## Visual checks against the PDF

Rendered pages were compared directly against the body markers, footer zones, provision wording and amendment notes. These are targeted project checks, without an independently double-reviewed corpus.

| Article | PDF pages | Verified sample result |
|---|---|---|
| 21A | 42 | Marker 2 links to the 86th Amendment insertion. The note records 1 April 2010. |
| 300A | 201 | The marker precedes Chapter IV. The 44th Amendment is shown with that Chapter scope. |
| 330A, 332A, 334A | 221, 223, 224 | Visible footnotes cite sections 3, 4 and 5 of the 106th Amendment respectively. All three record 16 April 2026. Article 334A's text separately contains implementation conditions. The notes do not establish operational status. |
| 243D | 150, 152 | The 73rd Amendment insertion note applies to Part IX. Article 243D is within that Part. |
| 243T | 158, 160–161 | The 74th Amendment insertion note applies to Part IXA. Article text continues onto page 161. |
| 19 | 40–42 | Reviewed repeated numbering, word-level markers, three clause targets on page 41 marker 4 and an omitted subclause. A same-page ibid. reference resolves to the preceding named Act. Retrospective wording without a calendar date remains undated. |
| 368 | 259–260 | Reviewed the multiline heading, clause continuation, selected ibid. references, and the bracket enclosing clauses (4)–(5). The original footnote includes the judicial invalidity annotation. Page 260 marker 1 stays out of public history because automated scope misidentifies the proviso edge. |
| 31 | 47 | The omission is stated inline. The page's markers 2 and 3 annotate nearby headings. No amendment history is manufactured from those notes or from the inline annotation. |
| 21 | 42 | The extracted text has no reviewed amendment footnote. Nearby page notes belong to other provisions. |

Opaque white overpainting in the source conceals old date wording on pages 221, 223 and 224. The positioned original ingestion records are preserved. The index reconciles visible wording with later drawing sequences, and the reviewed notes match the rendered text. A separate display string restores superscript digits without altering the source wording field. Blank and separator handling is layout-specific to the pinned edition. Simple line grouping alone does not establish correct hierarchy on tables, complex provisos or marginal headings.

A continuation with no unambiguous marker remains separate for review. The index supports joining a visually reviewed consecutive-page continuation and preserving both PDF page numbers. That behavior was verified with a synthetic test. No specific cross-page footnote continuation was confirmed in the review set. Printed page numbers are recorded only where the profile finds matching physical evidence in the margin. [Official PDF](https://www.legislative.gov.in/static/uploads/2025/08/b9a933fb88c0a5afba254256bc55a3f0.pdf)
