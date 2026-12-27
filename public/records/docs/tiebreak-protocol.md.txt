# Can three-edit forecasts resolve local ties?

Keep the [holdout](holdout-protocol.md) domain and question cost.
Always ask one outside question. Take two panels of 48 with seeds
2026122614 and 2026122615. Exclude all previous behaviors through
holdout, constants and duplicates as before. Use the holdout predictor
with row index 1000+i for zero-based i across panels.

Keep all points maximizing the sum of 16 local signed forecasts.
Among these only, maximize the sum of four three-edit signed forecasts
on the same four disjoint groups of 225 per target. Give each target
weight one and average uniformly over remaining ties. Compare total
signed tests saved with uniform averaging over the original local ties.
Require a strict improvement in both panels. Include singletons and
unchanged ties. No skips, threshold tuning or outcome-based exclusions.

Report paired wins, ties and losses per target, how often the set
narrows, best available gain inside the local ties and best anywhere.
Secondary frozen picks use the same random permutation for both rules.
Freeze predictions and scorer by checksum before discovery. Cross-check
all positive gain sets with the binary oracle and replay both frozen
picks and original suites against every vector. No significance claim.
