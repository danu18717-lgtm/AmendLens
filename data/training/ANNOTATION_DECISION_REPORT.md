# Pilot refinement annotation decisions

These are proposed annotation decisions under unchanged taxonomy v0.2.0. Existing seed labels remain as supplied. The refined pilot is a separate pending-review artifact.

## Seed adjudication proposals

| Seed | Proposed disposition | Reason and counterexample |
| --- | --- | --- |
| domain-7-4 | Retain 7 provisionally. Ask for context before adding 1. | Threatening messages support digital harassment. A stated police complaint, investigation, or a concretely described criminal threat independently supports 1. Do not infer its legal character from the word “threatening” alone. |
| domain-7-5 | Retain 7. | Credential capture by a fake site is the digital issue. Add 1 when distinct criminal conduct or procedure is described, such as reporting a suspected fraud. A fake link alone should not automatically create a second label. |
| domain-6-5 | Retain 6. | Ordinary land-acquisition procedure fits the specialist domain. Add 12 for an independently stated public decision, review, disclosure dispute, or procedural-fairness challenge beyond the acquisition question. |
| domain-11-2 | Retain 11. | A licence renewal refusal and a question about ordinary renewal fit Motor Vehicles. An independent challenge to the process used by the public authority, such as a denied hearing or denied records, can also support 12. |
| domain-13-4 | Retain 13. | Ordinary eligibility and review of a legal-aid decision fit Legal Aid. Add 12 when the scenario separately challenges public authority procedure, such as a refused disclosure request or defect in a separate agency review. |
| overlap-4 | Retain 0 and 12 provisionally. | The speaker explicitly raises unequal treatment and a separate appeal-procedure issue. Constitutional equality identifies the issue raised. It should never certify discrimination. A bare permit refusal without facts or an explicit constitutional challenge would supply only the administrative issue. |
| clarify-2 | Retain clarification-required. Preserve the original supported observation 10 and unresolved candidate 7 in the seed provenance. | The seed mentions a bank debit and uncertainty about use of a phone. The combined export has null classification labels, vector, and mask until clarification. No supervised negative or out-of-scope flag is inferred. |

## Revised pilot examples

| Group | Original IDs | Proposed IDs | Decision |
| --- | --- | --- | --- |
| pilot-068 | 3, 10 | 3, 10 | Rewrite both languages around a returned defective mixer and a disputed bank refund for that same purchase. The shop transaction and the bank dispute are independently stated. |
| pilot-091 | 1, 3, 7, 10 | 1, 7, 10 | Rewrite the scenario around a fake refund link, a police report and a bank dispute. Remove the separate defective-product issue and corresponding Consumer Protection label. |
| pilot-092 | 4, 6, 9, 12 | 9, 12 | Rewrite the scenario around quarry waste entering a canal and a refused inspection report. Remove wages and private title because neither is supported by the revised story. |
| pilot-035, pilot-036 | 8 each | 8 each | Keep both pending formulations in one academic-recognition family with seed-domain-8-4. One asks after an actual credit-recognition rejection and the other checks a provider’s claim. |

For future motor-vehicle overlaps, use incidents with connected issues. Examples include an alleged hit-and-run plus a motor accident claim, a traffic matter where the citizen seeks legal aid, or a vehicle licensing dispute with an independently described procedural issue. Add only labels supported by the stated facts and track per-domain representation among multi-label groups independently of the balanced single-domain quota.
