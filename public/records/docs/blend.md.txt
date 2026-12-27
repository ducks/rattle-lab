# Should three-edit evidence override local winners?

**Keep the replicated tie-breaker for now.** Pooling all twenty forecasts
gained 0.79 tests on panel A and lost 1.10 on B. It failed the
[protocol](blend-protocol.md) requirement to improve on both. Only
four targets forced a switch away from every local winner, so the
experiment tells us little about strict overrides alone.

For each of 192 fresh targets both methods choose one of 240 outside
points. Savings subtract the cost of the question and the minimum
remaining tests needed to determine all 49 old answers from the old
minimum. The [baseline](replication.md) maximizes the sum of 16 local
forecasts, then uses four three-edit forecasts to break ties. The
challenger maximizes the sum of all twenty. Both see the same samples.

## Signed tests saved

Each target has weight one split equally across the final tied
choices for each rule. Wins and losses compare those two averages.

| Panel | Baseline | Pooled votes | Change | Wins | Ties | Losses |
|---|---:|---:|---:|---:|---:|---:|
| A | 18.82 | 19.61 | +0.79 | 2 | 94 | 0 |
| B | 29.99 | 28.89 | −1.10 | 2 | 90 | 4 |
| Total | 48.81 | 48.50 | −0.31 | 4 | 184 | 4 |

Calculations use unrounded values. Removing each panel's largest
improvement left +0.29 in A and −1.85 in B. The local-only average
saved 47.93 overall. With hindsight the best local winners would
save 111, the best remaining after baseline tie-breaking 95, and
the best unrestricted questions 161.

The secondary frozen picks use a shared shuffle. Twelve changed.
Two helped, one hurt and nine preserved cost. A went from 18 to 19
and B stayed at 31. The pooled total went from 49 to 50, reversing
the direction of the small primary difference.

## Why choices changed

On 174 targets the winning sets were identical. If a lower local
score is exactly offset by a higher three-edit score, pooling adds
options to the baseline set. If the higher score more than offsets
the gap, every baseline winner drops out.

| Effect of pooling | Targets | Change in expected savings |
|---|---:|---:|
| Added ties | 14 | −0.60 |
| Replaced all local winners | 4 | +0.29 |

All four replacements occurred in A. Only row 67 changed its expected
saving among those four. The largest loss came from adding ties on
row 115. All eight baseline options saved at least two tests. Among
the 43 pooled options, 16 broke even and 13 saved only one. Expected
savings fell by 1.35 tests. On row 125 the only baseline option cost
an extra test. Six of eight pooled options broke even, improving
expected savings by 0.75.

## Two checked examples

These frozen picks were selected for inspection after scoring. In
both cases a one-unit local lead was exactly offset by the three-edit
votes. Suite sizes include the outside question.

| Row | Target | Old size | Baseline point and hits | Pooled point and hits | Paid sizes |
|---|---:|---:|---|---|---|
| 115 | 8419830 | 10 | (5, 7) caught 3 | (−6, −7) caught 2 | 8 → 9 |
| 125 | 176819 | 2 | (5, −8) caught 0 | (7, −4) caught 1 | 3 → 2 |

The [audit](../solver/blend_audit.py) uses ten rivals for row 115
and two for row 125. AnTT and core check that each rival differs
on the old grid, no old point catches two, and the outside hit counts
match the table. The controls require rejection of one extra hit
at `result0`. Counting by hand, every survivor needs a distinct old
test. The stored suites attain those bounds.

## Replay

Run `make blend` and `make check` in `nix develop`. The
[manifest](../solver/blend-frozen.sha256) froze the protocol,
[choices](../solver/blend-choices.json) and [scorer](../solver/blend_score.py)
locally before discovery. The original predictor independently
reproduced all 192 baseline sets and picks. In the choices file,
`top` and `point` refer to the baseline, `tied` and `pick` to pooling.
The score arrays begin at point ID 49.

The [results](../solver/blend-results.json) include all signed savings.
The scorer compares all positive sets with the earlier binary oracle.
The [log](../solver/blend.log) records Rust replay against 14,348,907
vectors per target. The inherited “selected and best” line counts
204 unique frozen proposal suites. Three batches of 64 cover the
original suites. Search, minimization and model correspondence remain
trusted. The model checks cover the examples only. No significance
or runtime claim.
