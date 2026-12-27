# Do separate rivals expose losses?

**Keep asking the sampled question under the one-test cost model.**
The three-edit score ranked losses best when pooling the panels, but
lost to local disagreement on panel B. The majority rule missed every
loss among the 96 frozen picks.

The [protocol](holdout-protocol.md) retained the [local predictor](disagreement.md).
Each target gets one outside question. We charge one test for asking
and minimize the remaining tests needed to determine the original 7×7
grid. A loss means the outside question displaced no old test.

After choosing, we drew 900 vectors exactly three edits from the target,
outside the one- and two-edit neighborhood used to choose the question.
Each of four disjoint groups of 225 forecast its own net saving. The
risk score counts groups predicting loss. Three or four trigger a warning.
Disjoint parameters can still produce identical answers.

## Ranking

For a loss and a safe choice on different targets in the same panel,
how often does the loss rank higher? Ties receive half credit. Each
target splits its weight equally over its top choices. Pooling weights
panels by eligible pair weight.

| Risk score | A | B | Pooled |
|---|---:|---:|---:|
| Three-edit loss votes | 71.3% | 55.5% | 61.9% |
| Local disagreement | 54.7% | 62.0% | 59.1% |
| Lower local mean | 60.5% | 53.3% | 56.2% |

The score beat chance and lower mean on both panels. It failed the
predeclared requirement to beat every control on both.

## Net tests saved

| Policy | A | B | Total averaging ties | Frozen picks |
|---|---:|---:|---:|---:|
| Always ask | 12.81 | 16.92 | 29.73 | 27 |
| Ask on positive mean | 10.34 | 10.95 | 21.29 | 19 |
| Skip local warnings | 12.19 | 12.05 | 24.25 | 22 |
| Skip randomly at the three-edit warning rate | 12.79 | 16.83 | 29.62 | 27 |
| Skip three-edit warnings | 12.69 | 16.78 | 29.47 | 27 |

Averaging ties, the rule triggered only 0.34 expected warnings across
96 targets. It avoided 0.018 tests in losses and forfeited 0.276 in gains.
On the frozen picks, no question received more than two loss votes.
Of seven actual losses, three received one vote and four received none.
The majority threshold saw too little use to support a general conclusion
about other cutoffs.

## A shared blind spot

Row 81 was selected after scoring. For target 9370306 all 16 local
votes and all four holdout votes predicted zero at (6, 4). The minimum
went from four to five. The [audit](../solver/holdout_audit.py) uses
seven rivals. AnTT and core checked that each differs somewhere on
the old grid, each old point catches at most two, and (6, 4) catches
none. AnTT rejected a one-hit claim at `result0`. By hand, three old
questions can catch at most six rivals. Four remain necessary even
after paying for the new one. The stored suites attain these bounds.

A follow-up worth testing is to use three-edit evidence to choose
among tied proposals. Even perfect skipping could recover only the
9.18 expected losses. Choosing the best local tie with hindsight
would save 69 tests in total, up from 29.73. Choosing from all 240
outside points per target would save 109. Both are retrospective ceilings.

## Evidence

Run `make holdout` and `make check` in `nix develop`. The
[choices](../solver/holdout-choices.json), [scorer](../solver/holdout_score.py)
and protocol were frozen locally by checksum before discovery. After
discovery a lint fix changed only the predictor's return dictionary
syntax. Its original SHA-256 was
`a8e494645295e60a0678cc63d934296fef7f35f9ff5ad07ff40d09e6ce42511a`.
The [manifest](../solver/holdout-frozen.sha256) records the formatted
predictor. Regenerated votes matched the original choices.

The [results](../solver/holdout-results.json) include all signed gains.
The [log](../solver/holdout.log) records the positive-set cross-check
through successful scoring and the Rust replay of all 96 original and
96 selected suites against 14,348,907 vectors each. The inherited
“selected and best” line counts one selected suite per target.
The model check covers the example only. Search, minimization and
model correspondence remain trusted. No significance claim.
