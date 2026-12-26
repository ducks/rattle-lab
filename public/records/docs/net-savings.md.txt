# How many tests can one question save?

**Sampling led on both panels after averaging over ties.** It saved
12.74 tests in expectation across 48 targets. The next best rule, pair
counting, saved 10.48. The exact questions selected before discovery
reversed that order by one test. They saved 13 and 14 respectively.

There was room to save 55 tests. Even the leading predictor captured
only about 23% of that opportunity on the primary measure.

## What changed

The [previous experiment](switch-forecast.md) gave equal credit for
saving one test and saving eighteen. Here we count how much work
remains. The old suite must resolve every answer on a 7×7 grid.
Pick one of 240 additional points within 17×17. Ask that question
and redesign the remaining old tests. The new suite must determine
the old grid and the answer at the selected point. No other outside
answer is required.

If the old minimum is ten and the new question leaves seven old tests,
we save two. If ten old tests remain, we lose one. The rule has to pay
for its guess.

The group predictor already optimized this quantity on 450 nearby
networks, but often gave many points the same score. The new
[predictor](../solver/net_predict.py) takes 16 samples of 225 neighbors
each from that same pool, without replacement within each sample.
It solves the minimum test problem separately on each sample and
chooses the point with the largest average saving. A point can help
with a particular subset even when the full neighborhood produces a tie.
The median number tied for first dropped from 145 for group to 23.5 for
sampling. The extra computation was not timed.

## Two fresh panels

Commit `76fb55f` froze the [protocol](net-savings-protocol.md) and
[decisions](../solver/net-choices.json) before full-family discovery.
The two panels contain 24 targets each, with distinct nonconstant
17×17 behaviors absent from the earlier forecast cohorts.

We average signed savings uniformly over each method's tied top points
for each target, then add those averages. A gap is the number of
additional tests we could have saved with the best outside choice for
each target. Totals use unrounded values.

| Rule | A saved | B saved | Total saved | Gap to best | Frozen picks saved |
|---|---:|---:|---:|---:|---:|
| Sampling | 4.54 | 8.20 | 12.74 | 42.26 | 13 |
| Pair | 3.45 | 7.03 | 10.48 | 44.52 | 14 |
| Switch | 1.32 | 4.87 | 6.19 | 48.81 | 3 |
| Single | 1.38 | 4.80 | 6.19 | 48.81 | 2 |
| Group | 1.32 | 4.41 | 5.73 | 49.27 | 5 |
| Uniform point | 0.10 | 2.20 | 2.30 | 52.70 | — |
| Keep old suite | 0 | 0 | 0 | 55 | 0 |
| Best point with full information | 24 | 31 | 55 | 0 | — |

The predeclared comparison required beating every predictor, uniform
choice and keeping the original suite on each panel. Sampling met
that criterion. Removing the first target with the greatest available
saving (index 9) left sampling ahead of pair by 12.51 to 10.27 in
expectation. This is a bounded comparison and gives no confidence
guarantee for future targets.

The old minima totaled 325. Across the 48 targets the best available
savings were zero on 14, one on 17, two on 13 and three on four.
Letting the best rule skip a question would still save 55. Every target
had at least one break-even or better choice.

| Frozen method | Shorter | Same size | Longer |
|---|---:|---:|---:|
| Sampling | 16 | 26 | 6 |
| Pair | 19 | 21 | 8 |
| Switch | 10 | 29 | 9 |
| Single | 7 | 34 | 7 |
| Group | 14 | 23 | 11 |

The sampled picks saved 19 tests on the 16 improvements and spent six
more on losses. That leaves 312 tests overall. The pair picks left 311.
An interesting next question is whether the local score can tell us
when to skip buying a question, without looking at the full family.

## Moving two steps saves two tests

For target 3653849 (panel B, index 5), the switch chose (−8, −8).
Sampling and pair counting both picked (−6, −8). We examined this
example after scoring.

There are ten rival networks that each differ from the target at
some old point. No old question catches two of these ten. That forces
at least ten old tests. The old suite of ten worked.

| Outside question | Rivals caught among the ten | Old questions still necessary | Total including new point |
|---|---:|---:|---:|
| (−8, −8) | 1 | 9 | 10 |
| (−6, −8) | 3 | 7 | 8 |

No point on the whole 17×17 grid catches more than three of those
rivals. After buying one question, at least seven old tests must remain.
The sampled point reaches the bound. It replaces (−3, −3), (−2, −3)
and (−1, −3) while keeping the other seven questions.

## Evidence and limits

Run `nix develop`, `make net-savings` and `make check`. See the
[results](../solver/net-results.json) and [replay log](../solver/net-savings.log).
Point IDs order integer pairs by maximum absolute coordinate, then x
and y. Each gain array spans IDs 49 through 288. Suites list the paid
point first.

* The [scorer](../solver/net_score.py) computes all 11,520 gains.
  It adds missed rivals until a shortest cover of the current witnesses
  also catches every remaining rival. Every sufficient suite must cover
  those witnesses. The positive gains matched the earlier binary solver.
  They share an evaluator and cover algorithm. [Small brute-force
  tests](../scripts/test_net_savings.py) check exact costs independently.
* Direct Rust enumeration checked 170 distinct target and point selections
  against all 14,348,907 concrete parameter vectors apiece. This includes
  the losing guesses and one best point per target. Search, encoding and
  general optimality calculations remain trusted.
* The [example audit](../solver/net_audit.py) separately replayed the
  ten old questions. AnTT and core at the [pinned revision](../repair/revision)
  checked the ten old hits, disjointness, both outside counts and the
  upper bound of three for the mathematical model. AnTT rejected a
  proposed bound of two. The final counting step is by hand.
  Executable correctness and compilation remain unverified.
