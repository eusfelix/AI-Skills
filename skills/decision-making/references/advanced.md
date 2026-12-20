# Compare options when forecast probabilities are unknown

Start with hard constraints. Eliminate options that cannot meet a required recovery deadline even if they are cheaper. For the remaining options use comparable total costs over the same period, including switching and exit costs.

| Option | Low demand | High demand | Worst regret |
| --- | ---: | ---: | ---: |
| Fixed | 90 | 100 | 30 |
| Elastic | 60 | 145 | 45 |
| Hybrid | 75 | 110 | 15 |

Regret is the extra cost over the cheapest feasible choice in each column. The minima are 60 and 100. Hybrid loses 15 or 10, so it minimizes the worst missed saving. Elastic wins under low demand. Fixed has the lowest maximum total bill. Ask which exposure matters if it changes the choice.

Recompute after including uncertain fees. A hybrid surcharge of 16 raises its worst regret to 31, making Fixed preferable under that rule. Never silently assign equal probabilities. Give the decision rule, the sensitivity threshold and the cheapest fact that could reverse the recommendation.
