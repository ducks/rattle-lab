# Should three-edit evidence change the local winner?

Keep the [replication](replication-protocol.md) cost, target distribution
and sample sizes. Take two new panels of 96 with seeds 2026122618
and 2026122619. Exclude all earlier cohorts through replication, constants
and duplicate 17×17 behaviors. Use the holdout sampling and shuffle
seeds with offsets 4000 and 5000 plus the within-panel zero-based index.

For each of 240 outside questions compute L, the sum of 16 local
signed savings, and F, the sum of four three-edit savings. Compare
the replicated baseline maximizing (L,F) lexicographically with
maximizing L+F. This gives every sample one vote. Neither method
skips. Average uniformly over all remaining maxima per target and
require strictly greater total signed savings on both panels. Report
paired counts, changes after dropping each panel's largest gain,
and secondary single picks using the same shuffled order. Report
how often the new maxima include or require leaving the local top
set, the original local-only average and hindsight ceilings.

Freeze code, protocol and choices by digest before discovery. Include
every target, cross-check positive sets with the binary oracle and
replay both individual choices and old suites against all vectors.
No weight tuning, statistical significance or runtime claim.
