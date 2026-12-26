# Can the predictor tell when it is wrong?

**Disagreement was a poor warning of a wasted question.** Among 48
frozen guesses, 11 triggered a warning. Skipping them would have
prevented one extra test and forfeited seven tests in savings. We
would use the sampled predictor without this warning on these data.

## What counted as wrong

A new question costs one test. It pays off when it lets us remove
at least two old questions while still determining every answer on
the original 7×7 grid. We call it costly when we cannot remove even
one old question. This study tests detection of that loss. A wrong
estimate of the size of a saving is a different forecasting error.

The [abstention study](abstention.md) skipped questions based on the
mean local forecast. This time we kept the same point selection and
asked whether the spread of the local votes could warn us instead.
We froze the [protocol](disagreement-protocol.md), [votes](../solver/disagreement-choices.json)
and [scorer](../solver/disagreement_score.py) in commit `16d57d7`
before searching the full family.

For each of 48 fresh targets, 16 overlapping samples each contain
225 of the 450 nearby networks. Each sample estimates the saving
for each possible outside question. Pick a point with the highest
mean. Classify its 16 estimates as loss, break-even or gain. Of the
120 pairs of votes, how many fall into different classes? Warn at
40 or more. The same samples select the point and supply the warning.

## Did higher disagreement identify costly questions?

Pick a costly choice and a safe one on different targets within the
same panel. How often did the costly one have the higher risk score?
Give half credit to ties. The primary analysis splits each target's
weight equally among its top questions. Pooling weights the two panels
by their eligible pair counts.

| Risk score | Panel A | Panel B | Pooled |
|---|---:|---:|---:|
| More disagreement | 21.9% | 50.4% | 37.3% |
| Lower predicted mean saving | 71.1% | 52.2% | 60.9% |
| Chance | 50% | 50% | 50% |

Disagreement trailed the mean in both panels. The separate frozen
picks gave disagreement 59.8% pooled, but there was only **one actual
loss per panel**. Those scores swung from 23.9% to 95.7%. The data
are too sparse to conclude that reversing the warning would work.

## Did skipping warnings save tests?

| Policy | Panel A | Panel B | Total saved averaging ties | Frozen picks saved |
|---|---:|---:|---:|---:|
| Always ask | 4.31 | 9.04 | 13.35 | 17 |
| Ask only on a positive mean | 3.13 | 8.21 | 11.34 | 12 |
| Skip at random at the warning rate | 3.23 | 7.16 | 10.39 | 13.25 expected |
| Skip warnings | 2.13 | 5.02 | 7.15 | 11 |

Averaging ties, the warning avoided 0.69 tests and gave up 6.89.
It lost to all three controls on both panels. The numbers below
describe exactly what happened on the individual frozen picks.

| Votes | Costly | Break-even | Helpful | Total |
|---|---:|---:|---:|---:|
| Unanimous | 1 | 16 | 5 | 22 |
| Some disagreement below threshold | 0 | 10 | 5 | 15 |
| Warning | 1 | 5 | 5 | 11 |

One reason is visible in the votes. Six of the eleven warnings fired
without a single sample predicting a loss. For example, seven votes
for break-even and nine for saving one test produce 63 disagreeing
pairs. That triggered a warning on target 5294507, where asking did
save one test. The score treats disagreement about upside as a risk.

## When every vote says zero

These cases were chosen after scoring. All 16 estimates were zero on
both of the first two rows. The third triggered a warning with 65
disagreeing pairs and had the largest saving among the frozen picks.

| Index | Target | Outside point | Old minimum | With the point | Tests saved |
|---|---:|---|---:|---:|---:|
| 0 | 5937187 | (−8, 4) | 10 | 8 | 2 |
| 11 | 12426340 | (−3, −8) | 7 | 8 | −1 |
| 40 | 1126100 | (−4, −8) | 10 | 7 | 3 |

For index 11, seven rival networks each make a mistake on the old
grid. No old question catches two of those seven. The chosen point
catches none, so all seven old questions are still needed. In row 0
the chosen point catches three of ten such rivals. In row 40 a separate
set of six rivals survives the chosen point and requires six different
old questions. The stored suites attain the corresponding lower bounds.

Agreement among overlapping samples cannot rule out shared blind spots.
A next question is whether a separate set of rivals outside the local
neighborhood can expose a problem that resampling the same pool misses.

## Replay and limits

Run `nix develop`, `make disagreement` and `make check`. The
[results](../solver/disagreement-results.json) use the same point IDs
as the [net savings study](net-savings.md). The [log](../solver/disagreement.log)
includes exact replay counts, model digests and negative controls.

* Rust checked the original and proposed suites for all 48 targets
  against 14,348,907 parameter vectors each, including skipped proposals.
  The inherited “selected and best” log line counts one selected suite
  per target. The old binary oracle cross-checks which points save tests.
* The [audit](../solver/disagreement_audit.py) recomputes the primary
  rankings directly from individual tied points. [Unit controls](../scripts/test_disagreement.py)
  check vote classes, weights and the exclusion of same-target pairs.
* AnTT and core at the [pinned revision](../repair/revision) checked
  disjoint error sets, old hits and the outside hit counts for the
  examples. AnTT rejected a wrong claim of one hit for each set.
  Lower bounds use counting by hand. The executable search, minimum
  solver and model correspondence remain trusted. These experiments
  do not measure statistical confidence or production reliability.
