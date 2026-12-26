# Can we shrink the suite just by deleting tests?

Retrospective follow-up to [interval transfer](interval.md). Use all rows
of solver/interval.json with no endpoint counterexample and a strictly
smaller final minimum. We know there are ten. Keep repeated behaviors.
Freeze the input files by digest before computing repair costs.

For each starting set S and recorded final minimum k, minimize the number
of points in T outside S over sufficient size-k sets T on the centered
17 × 17 square. A replacement costs one new question. Deleted questions
are free. Report the number that need zero new questions, all individual
bounds and a concrete final suite. Compare with simply using the existing
final suite. No claim about other families or grids.

Start with the final rival witnesses. Compute a cheapest cover of these
witnesses ordered by size then additions. Query the full ternary endpoint
on that candidate. If a rival survives, independently verify the returned
network, add its disagreement set and repeat. Every sufficient suite must
hit every recorded set. A passing cover at the lower bound closes the gap.
After 100 candidate queries per case use the recorded final suite as an
upper bound and report any remaining uncertainty. Validate the fallback
separately. Abort on inconsistent counts or invalid witnesses.

Compare the optimization with brute force on small sets. Include a control
where deleting alone fails. Trust the enumerator, solver and previous
minimum counts. This phase is computational and makes no new proof claim.
