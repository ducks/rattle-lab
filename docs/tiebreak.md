# Can three-edit forecasts resolve local ties?

**A small gain on both panels, sensitive to individual targets.**
Choosing among locally tied questions using three-edit forecasts saved
42.66 tests across 96 targets, versus 41.43 with uniform tie-breaking.
The gain was about 0.013 tests per target.

Both rules pay for one outside question, then minimize the remaining
old questions needed to determine every answer on the 7×7 grid.
We kept every question tied for the highest total signed saving across
16 local samples. The new rule retained the ones with the highest
total signed saving across four disjoint groups of 225 three-edit
rivals from the [holdout design](holdout.md). A negative forecast
still leads to a purchase.

## Primary comparison

Average uniformly over the remaining ties for each target, then sum.
Wins and losses compare the two averages on that target. All targets
count, including those with a unique local winner.

| Panel | Local | Three-edit | Change | Wins | Ties | Losses |
|---|---:|---:|---:|---:|---:|---:|
| A | 13.57 | 14.00 | +0.43 | 14 | 23 | 11 |
| B | 27.86 | 28.67 | +0.80 | 10 | 29 | 9 |
| Total | 41.43 | 42.66 | +1.23 | 24 | 52 | 20 |

Totals use unrounded values. The rule met the [protocol](tiebreak-protocol.md)
criterion of a strict gain in each panel. As a post-hoc sensitivity
check, removing the largest improvement in each panel changes A to
−0.29 and B to −0.23. The result warrants replication.

Of 89 targets with local ties, 65 had fewer options after refinement.
Across all 96 targets, 83 still had ties. With hindsight the best point
inside each local tie set would save 75 tests in total. The best
outside point anywhere would save 104. These are ceilings.

## Frozen picks

Both methods used the same shuffled order to choose a single point.
The chosen point changed 34 times. Seven changes helped, three hurt
and 24 left the suite size unchanged. Savings went from 14 to 14 on
A and 20 to 23 on B. This secondary comparison did not improve on both
panels.

Two examples chosen after scoring show why the comparison is fragile.
The table includes the new question in each suite size.

| Row | Target | Old minimum | Local pick | Refined pick | Change in savings |
|---|---:|---:|---|---|---:|
| 11 | 10196021 | 10 | (6, 2) costs 7 | (8, −2) costs 10 | −3 |
| 77 | 4132854 | 6 | (2, −4) costs 6 | (7, −8) costs 4 | +2 |

In row 11 both points scored nine across the 16 local votes. The
three-edit totals were −1 and +1. The favored point caught only one
of ten rivals while the discarded point caught four. In row 77 the
local totals were zero and the three-edit totals were zero and one.
The picks caught one and three rivals respectively, using separate
sets of six rivals for the two bounds.

For each set, AnTT and core checked that every rival differs on the
old grid, no old question catches two, and the outside hit count is
as stated. AnTT rejected a zero-hit claim at `result0` for each case.
By counting, each survivor requires a different old question. Adding
the paid point gives the table's lower bounds, attained by the stored
suites. The [model audit](../solver/tiebreak_audit.py) covers these
examples. The search, minimization and model correspondence remain
trusted.

## Replay

Run `make tiebreak` and `make check` inside `nix develop`.
The [checksum manifest](../solver/tiebreak-frozen.sha256) froze the
[choices](../solver/tiebreak-choices.json), protocol and
[scorer](../solver/tiebreak_score.py) locally before discovery.
The [results](../solver/tiebreak-results.json) contain all 240 gains
per target and the suites for both frozen picks. The scorer checks
positive gains against the binary oracle. The [log](../solver/tiebreak.log)
records exhaustive replay against 14,348,907 vectors per target. The
inherited “selected and best” line counts 130 distinct proposal suites.
Three batches of 32 cover the original suites. No statistical
significance or runtime claim.
