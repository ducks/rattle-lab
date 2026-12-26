# When should we leave the tests alone?

**Requiring a positive forecast cost us more than it saved.** On 48 fresh
targets the rule skipped 25 questions. On the frozen picks, four skips
avoided adding a test, five missed a chance to remove one and 16 made
no difference. After averaging ties, the policy trailed always asking
on both panels.

The rule did identify a promising subset. If we have a limited budget
for new questions, picking these 23 targets looks better than picking
the same number at random. If the only goal is reducing the total number
of tests, the evidence favors asking the sampled question by default.

## Compare each question with its own absence

We took the [sampling predictor](net-savings.md) unchanged. Each target
gets a proposed question outside the original 7×7 grid. The predictor
estimates its net saving on 16 subsets of 225 nearby networks. The
new question already costs one test in that estimate.

The main rule asks only when the mean predicted saving is strictly
positive. A skip keeps the original minimum suite. We evaluated both
options for every target, including every skip. All methods must still
determine the answers on the 49 old inputs. They do not have to settle
every other point on the 17×17 grid.

Commit `9090ea2` froze the [protocol](abstention-protocol.md), [choices](../solver/abstain-choices.json)
and [scorer](../solver/abstain_score.py) before discovery. The two
panels contain distinct nonconstant behaviors on 17×17, excluding the
earlier cohorts. The primary measure averages uniformly over each
predictor's tied top questions and sums the signed savings.

| Policy | Questions bought | A saved | B saved | Total saved | Frozen picks saved |
|---|---:|---:|---:|---:|---:|
| Always ask | 48 | 10.59 | 4.93 | 15.52 | 13 |
| Ask if positive | 23 | 7.83 | 3.97 | 11.80 | 12 |
| Ask on a random subset of equal size | 23 | 5.74 | 2.05 | 7.79 | — |
| Always keep the old suite | 0 | 0 | 0 | 0 | 0 |
| Perfect accept or decline decision | varies | 11.57 | 7.72 | 19.29 | 19 |

The random subset buys on 13 targets in A and ten in B, matching the
positive rule. The last row is a ceiling given the same proposed point,
with foresight about its outcome. It cannot choose a different question.

Averaging ties, skipping avoided 2.20 tests in losses and forfeited
5.92 in gains. That left 3.72 fewer tests saved overall. The accepted
questions still incurred 1.57 tests in losses. Among the actual 23
purchases, ten shortened the suite, eleven broke even and two added a test.

There is a practical trade-off if outside questions have an extra
setup cost. On these data, asking on the 25 skipped targets saved an
additional 3.72 tests in expectation. Dividing by 25 gives a break-even
surcharge of about 0.15 old tests per outside question, beyond the
one test already charged. This is a retrospective calculation for
these two policies. We did not measure such a cost.

## What a zero forecast means

Exactly 24 targets had zero predicted gain. Asking on these targets
would have saved 3.76 tests in expectation. Only one forecast was
strictly negative. Treating zero as permission to ask saved 15.56
tests in expectation, just 0.03 more than always asking before rounding.
That tiny difference comes from the single negative forecast. We need
more such cases to learn whether that distinction transfers. Requiring
a predicted saving of at least a quarter test bought on 14 targets
and saved 10.73 in expectation. Both cutoffs were secondary checks.

Two examples chosen after scoring illustrate the limit of a zero forecast.
They started with the same minimum of ten questions.

| Global index | Target | Proposed input | Rivals caught out of ten | Tests if asked | Effect of skipping |
|---|---:|---|---:|---:|---|
| 25 | 14241706 | (2, 4) | 0 | 11 | Saved one |
| 26 | 11193817 | (−7, 6) | 2 | 9 | Missed one saving |

For each target we found ten rival networks, each wrong on at least one
old point. No old question catches two of the ten. The first proposed
question leaves all ten rivals to catch, so we still need ten old
questions. The second leaves eight. Counting the new question gives
lower bounds of eleven and nine. The stored suites attain both bounds.

## Replay and limits

Run `nix develop`, `make abstention` and `make check`. The
[results](../solver/abstain-results.json) store both suites and the
signed gain for every outside point. IDs use the [net savings](net-savings.md)
ordering. The [log](../solver/abstention.log) records both thresholds
used for sensitivity checks, the primary rule and the model checks.

* The Rust replay checks all 48 original suites and all 48 proposed
  suites against each of the 14,348,907 ternary vectors. The solver
  cross-checks the positive gain set with the prior binary oracle.
  [Controls](../scripts/test_abstention.py) cover exact thresholds,
  tied choices with opposite outcomes and corrupted decisions.
* [AnTT and core](../solver/abstain_audit.py) checked ten old hits,
  disjoint errors and the proposed point's hit count in each example
  at the [pinned revision](../repair/revision). AnTT rejected one hit
  in each case. The counting step is by hand. The general search,
  minimum computation and encoding remain trusted.
* No significance or runtime claim. All policies first compute the
  same proposal. A skip changes which tests are used, leaving
  prediction cost unchanged.
