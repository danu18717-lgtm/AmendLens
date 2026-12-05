# Proposed split report

The proposed algorithm uses a fixed seed to deterministically prioritize larger and rarer scenario families. A greedy pass minimizes weighted deviations from training, validation and test targets for record counts, both languages, categories and all 14 positive labels. A local improvement pass moves only whole families. Repeating the procedure and reversing the input produced identical assignments.

| Partition | Target | Proposed records | English | Kannada |
| --- | ---: | ---: | ---: | ---: |
| Train | 1600 | 1602 | 801 | 801 |
| Validation | 200 | 198 | 99 | 99 |
| Test | 200 | 200 | 100 | 100 |

All 14 labels appear in each partition. The machine-readable metrics contain each label and category count. The leakage audit checked family exclusivity and all same-language cross-partition pairs at character-four-gram Dice 0.55. It found zero pairs above threshold. This screen cannot exclude semantic leakage, so resolve remaining family and replacement decisions before training. Assignment existed only in memory and no split assignments were exported.
