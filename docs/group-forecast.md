# When does the whole group help?

**The new rule did not beat the pair rule on our planned comparison.**
Its one-shot choices worked more often, but so many questions tied that
the ranking depended on which equally rated question we picked.

The [previous study](pair-forecast.md) showed that looking at pairs of
mistakes could miss a question that helps with a whole group. This time
we asked what would happen if we solved the entire testing problem on a
small sample of rival networks before picking a question.

## One guess, two ways of counting

We froze the [protocol](group-forecast-protocol.md), all
[choices](../solver/group-choices.json) and their ties in commit
`75b8ef5` before full discovery. Two fresh panels contained 24 targets
each. No 17×17 target behavior repeated within or between panels or
matched the preceding plateau and pair cohorts.

Each rule sees the same 450 one- and two-parameter neighbors. It can
pick one of 240 points outside the old 7×7 grid within 17×17. Success
means that asking this question and rearranging the old questions can
reduce the total needed to determine all 49 old answers. The new question
counts toward the budget. The other 239 outside points are out of scope.

* **Single** maximizes how many individual error patterns the point catches.
* **Pair** maximizes how many pairs it catches that have no shared old mistake.
* **Group** computes the minimum test count against the entire neighborhood.
  For each outside point, remove the rivals it catches and solve again
  for those still wrong somewhere on the old grid. Subtract that cost
  plus one from the original minimum. Choose the largest saving.

Suppose a rule gives ten points its best score and three of those points
work. It earns 0.3 expected successes for that target. Its frozen pick
earns either zero or one. We chose the first measure as primary before
seeing outcomes. Each row below sums over targets, including impossible
cases. Shorter suites were possible on 17 targets in A and 18 in B.

| Rule | A expected | B expected | Total expected | Frozen hits A + B |
|---|---:|---:|---:|---:|
| Group | 6.27 | 10.31 | 16.58 | 9 + 12 = 21 |
| Pair | 6.64 | 10.60 | 17.24 | 6 + 12 = 18 |
| Single | 6.46 | 10.04 | 16.50 | 8 + 9 = 17 |
| Uniform among 240 | 3.99 | 6.20 | 10.18 | — |

Expected totals use unrounded fractions. The group rule trailed the
pair rule on both panels. Its results exceeded uniform choice on both.
The small score differences on these particular targets do not establish
a general ranking.

## Where the signal came from

This split is exploratory. On 13 targets the local calculation predicted
a saving of one question. On the other 35 the best estimated saving
was zero. The [frozen rule](../solver/group_predict.py) always picked a
point, including when it predicted no improvement.

| Predicted saving | Targets | Saving possible | Median number tied | Group frozen hits | Group expected | Uniform expected |
|---|---:|---:|---:|---:|---:|---:|
| One | 13 | 13 | 15 | 10 | 9.83 | 3.78 |
| Zero | 35 | 22 | 185 | 11 | 6.75 | 6.40 |

On the second row the frozen picks beat their tie average by 4.25 hits.
This accounts for most of the gap between 21 and 16.58. A zero local
saving also missed 22 genuine opportunities. It gives little reason to
stop searching.

One next experiment would use the group rule only when it predicts a
strict saving and fall back to a simpler rule otherwise. That decision
needs a new cohort because this split suggested it.

## A concrete success

For target 4529973 (A, zero-based index 10), the group rule picked
**(−1, 8)**. Both earlier rules chose (0, 5), which did not save a test.

We selected eight rival networks after scoring. Every one makes an old
mistake. No old input catches more than one of these eight. Here are
the first two.

| Network | One old mistake | Answer at (−1, 8) |
|---|---|---:|
| Target 4529973 | — | 1 |
| Rival 3596394 | (0, 3) | −1 |
| Rival 8026527 | (−1, 3) | 0 |

The new point catches precisely those two among the eight. By counting,
we need at least eight old questions, or at least six old ones alongside
this new point. The old search found a minimum of eight. The new point
plus **(−1, −3), (0, −3), (1, −3), (1, 3), (−3, 1), (3, 3)** worked
against all 14,348,907 parameter vectors. Seven is therefore tight for
this chosen point.

## Checks and limits

Run `nix develop`, `make group-forecast` and `make check`. The
[results](../solver/group-results.json) record the old minimum, all
winning point IDs and successful selected suites, outside ID first.
Order points by maximum absolute coordinate, then x and y. The
[log](../solver/group-forecast.log) includes hashes and the model replay.

* The [scorer](../solver/group_score.py) uses the previous Rust discovery
  and savings search. The group predictor filters for old errors before
  discarding supersets. An outside-only error cannot remove an old
  obligation. [Small controls](../scripts/test_group_forecast.py) compare
  with brute force and include the three-way overlap missed by pair scoring.
* The direct Rust replay checked 42 distinct successful target and point
  selections against all vectors without symmetry reduction. Rules can
  choose the same point. Scores and missed opportunities depend on the
  discovery, minimum search and mapping between implementations.
* [AnTT and core](../solver/group_audit.py) checked the eight old hits,
  disjointness, the three displayed answers and the double hit in the
  deep model at the [pinned revision](../repair/revision). AnTT rejected
  a triple hit. The counting step is by hand. No proof of the executable
  enumeration, general forecasting accuracy or speedup is claimed.
