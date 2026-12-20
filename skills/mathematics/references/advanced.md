# Check conditional probability with a count table

A detector flags 90% of true defects and 5% of non-defects. Defects occur in 1% of items. What fraction of flagged items are defective?

Choose 10,000 hypothetical items so every expected cell is an integer.

| Actual state | Flagged | Clear | Total |
| --- | ---: | ---: | ---: |
| Defect | 90 | 10 | 100 |
| No defect | 495 | 9,405 | 9,900 |
| Total | 585 | 9,415 | 10,000 |

The condition is “flagged”, so the denominator is 585. The answer is 90/585 = 2/13, approximately 15.38%. Check with the independent expression (0.90 × 0.01) / (0.90 × 0.01 + 0.05 × 0.99).

Ask whether the stated 5% describes false alarms among non-defects or the false share of alerts. The latter already answers the complement. If prevalence is missing, keep it symbolic. For repeated tests avoid assuming independence without evidence.
