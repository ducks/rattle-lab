# Does three-edit tie-breaking still help on larger panels?

**Yes, by 7.25 tests across 192 fresh targets.** Both panels improved
on the primary measure. Panel B accounted for 6.31 of the 7.25 tests.
The average change was about 0.038 tests per target.

We doubled each [original panel](tiebreak.md) from 48 to 96 fresh
nonconstant behaviors. Both methods buy one outside question and
minimize the remaining tests needed to determine the old 7×7 grid.
The baseline chooses uniformly among the questions tied for best
total saving across 16 local samples. The tie-breaker keeps only
those with the highest total signed saving across four disjoint
groups of 225 three-edit rivals. We average uniformly over any
remaining ties. The [protocol](replication-protocol.md) required a
strict gain in each panel.

## Tests saved after paying for the question

| Panel | Local | Three-edit | Change | Wins | Ties | Losses |
|---|---:|---:|---:|---:|---:|---:|
| A | 41.86 | 42.80 | +0.94 | 25 | 47 | 24 |
| B | 23.53 | 29.84 | +6.31 | 28 | 49 | 19 |
| Total | 65.39 | 72.64 | +7.25 | 53 | 96 | 43 |

Totals use unrounded values. Wins and losses compare the two averages
on each target. Of 186 targets with local ties, 132 had fewer choices
after the second step. Across both panels, 169 still had ties.
With hindsight the best local choices would have saved 140 tests and
the best choices among all outside points would have saved 207.

In the first study, dropping the largest paired gain in each panel
reversed both results. This time, removing row 25 from A left **+0.24**
and removing row 178 from B left **+4.73**. This sensitivity check
was specified before discovery. The primary comparison keeps every row.

## Individual frozen choices

Using a shared shuffle for both methods changed 63 picks. Thirteen
changes helped, seven hurt and 43 preserved the test count. Savings
stayed at 44 in A and rose from 19 to 28 in B. This secondary comparison
did not meet the strict two-panel criterion. Row 178 illustrates why
the measures can differ. The rule narrowed 60 choices to eight and
improved the average by 1.58 tests. Both individual picks saved two.

## Two switches at zero local forecast

These cases were selected after scoring. Both pairs of points tied
at a local forecast of zero. Each row uses the same set of rivals
for its two points.

| Row | Target | Old minimum | Local point and hits | Refined point and hits | Paid suite sizes |
|---|---:|---:|---|---|---|
| 22 | 8647799 | 10 | (−6, 4) caught 2 | (7, −4) caught 0 | 9 → 11 |
| 107 | 9225253 | 7 | (5, −1) caught 0 | (8, −5) caught 3 | 8 → 5 |

The [audit](../solver/replication_audit.py) checks ten rivals in row
22 and seven in row 107. AnTT and core check that each rival differs
somewhere on the old grid, no old question catches two and the outside
hit counts match the table. The negative controls require AnTT to
reject a one-hit claim at `result0`. By counting, each remaining rival
requires a separate old test. The stored suites attain those bounds
after paying for the outside question.

## Replay and scope

Use `nix develop`, `make replication` and `make check`. The local
[checksum manifest](../solver/replication-frozen.sha256) covers the
[choices](../solver/replication-choices.json), protocol, predictor and
[scorer](../solver/replication_score.py) before discovery. A second
discovery run reproduced all 192 [result rows](../solver/replication-results.json).
The scorer cross-checks the positive gain sets for all 240 points per
target against the earlier binary oracle.

The [log](../solver/replication.log) records exhaustive Rust replay
against 14,348,907 vectors per target. The inherited “selected and
best” label counts 255 distinct frozen proposal suites. Three batches
of 64 cover the original suites. The model checks cover the examples
only. Search, minimum computation and model correspondence remain
trusted. Neither statistical significance nor forecast runtime was
assessed.
