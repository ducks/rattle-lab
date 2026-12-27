# When one more question saves a test

Rattle Labs research note · 27 December 2026

A network needed four tests to pin down its answers. Twenty forecasts agreed that adding a particular question would leave the cost unchanged. It raised the minimum to five. In another case, a question that triggered a warning reduced the minimum from ten to seven. We wanted to know what to do when nearby networks give unreliable advice.

Across four fresh panels, forecasts from more distant networks helped us choose among questions tied for first place. The advantage was small. In the larger replication, it amounted to about one extra test saved per 26 targets. Giving the same forecasts a vote on every question produced mixed results.

## What a test buys

Our targets are small networks with two inputs, two hidden layers of two rectified linear units each and one scalar output. Each of the 15 parameters is −1, 0 or 1. A test gives the target’s answer at one input. A sufficient suite rules out every rival that disagrees with the target anywhere on the original 7×7 grid. Networks that agree there may still have different weights.

We start from the smallest such suite. We can buy one of 240 additional inputs on a surrounding 17×17 grid and choose the remaining old tests again. If the minimum falls from ten old tests to seven old tests plus the new question, the saving is two. If the old minimum stays at ten, the saving is −1. We count tests, leaving computation time and the cost of obtaining particular labels unpriced.

The forecaster knows the target parameters. It samples rivals before the full search. For each target, 16 overlapping samples each contain 225 of the 450 vectors one or two parameter edits away. Each sample solves its own minimum test problem. We rank the questions by average signed saving. The targets were drawn as random ternary vectors with constant and repeated full-grid behaviors excluded. This does not sample behaviors uniformly.

## Warnings missed the costliest questions

On 48 targets, asking only when the local mean was positive saved 11.80 tests. Always asking saved 15.52. On a fresh 48, skipping when votes disagreed about loss, break-even or gain saved 7.15 against 13.35. Disagreement could mean that samples differed only about how much we stood to gain.

We then drew 900 distinct vectors exactly three edits away, split into four groups of 225. On 96 new targets, requiring three groups to predict a loss produced no warnings among the individual frozen picks. Seven of those picks lost a test.

The opening example was target 9370306 at (6, 4). Seven rivals each disagree somewhere on the old grid. Any old point catches at most two. The new point catches none. Three old tests can catch at most six, so four are still necessary after paying for the new question. This explains the loss despite twenty forecasts of zero. On target 1126100, the warning went the other way. Six rivals survived the question at (−4, −8) and required six different old points. A suite of seven including the new question attained that bound.

## A narrower use for distant rivals

We kept the locally best questions and chose among them using the four three-edit groups. Both rules always bought one question. For each target we averaged uniformly over any remaining top choices. This gives each target equal weight, even when many points tie. Each study required a strict improvement in both panels. We also recorded individual picks using a common shuffled order.

In the first study, tie-breaking raised savings from 41.43 to 42.66 tests across 96 targets. Dropping the largest gain in each panel reversed both comparisons. We doubled the panel size and repeated the rule on 192 fresh targets. Savings rose from 65.39 to 72.64. The increases were 0.94 and 6.31. Removing each panel’s largest gain left 0.24 and 4.73. Individual frozen picks tied in the first replication panel and gained nine tests in the second.

## What changed when every vote counted

On another 192 targets we added all twenty forecasts before ranking questions. Compared with the tie-breaker, savings rose by 0.79 tests in one panel and fell by 1.10 in the other. The winning set changed on only 18 targets. Four required leaving the local winners. The other fourteen kept those winners and added more choices.

Target 8419830 shows the risk. All eight baseline choices saved at least two tests. Pooling expanded the set to 43, including 16 that broke even. The expected saving fell by 1.35. On target 176819 the only baseline choice cost an extra test. Six of the eight pooled choices broke even. The expected saving rose by 0.75.

## How much uncertainty remains?

For this note we resampled paired target differences within each panel 20,000 times, keeping panel sizes fixed. The following are changes in tests saved per target and descriptive 95% percentile intervals.

Initial tie-breaking study · +0.013 [−0.039, +0.061]

Larger replication · +0.038 [+0.003, +0.075]

Pooling versus tie-breaking · −0.002 [−0.021, +0.015]

These intervals describe variation across sampled targets. They hold the forecasts fixed and do not account for trying several policies across studies. The interval analysis was added after scoring. It does not establish performance on another architecture or count the time spent forecasting.

## What was checked

We recorded protocols, choices and scoring rules before full discovery, using local checksums for the later studies. The records provide no independent timestamp. Rust replay checked original suites and frozen selections against all 14,348,907 parameter vectors per target. The minimum search and its encoding remain trusted.

For selected examples, AnTT and core checked old-grid errors, limits on how many rivals a point could catch and the new point’s hit count. The counting argument is by hand. The checks apply to the mathematical examples. They give no executable correctness or production assurance.

For this test-count objective we would keep three-edit tie-breaking. The next question is whether the distant evidence can overturn a local lead often enough to measure a benefit without also adding weaker choices to an existing tie.
