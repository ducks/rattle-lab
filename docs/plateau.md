# Can we predict the last change in test count?

**Prediction from weights alone worked poorly.** Looking only at nearby
networks got the exact answer on three of 24 cases. A more cautious
rule uses evidence from smaller grids. On 24 distinct nonconstant
targets it made seven forecasts, all correct, and declined to guess
on the other 17.

## What we asked

Suppose we know a desired behavior and want the fewest exact answers
that distinguish it from every different behavior allowed by the
architecture. On which grid does that minimum stop changing?

Here, *stop* means through the last sampled square. We use all integer
points in centered squares of sides 3, 5, 7, 9, 11, 13, 15 and 17.
A change on the last step gets side 17 by convention. There is no
evidence of persistence beyond it.

For the fresh experiments we kept the two hidden layers of width two
and restricted all 15 parameters, including biases, to −1, 0 or 1.
That permits a direct check of all 14,348,907 parameter vectors per
target. The [previous experiment](saturation.md) allowed seven values
per parameter. We use its results only for retrospective comparisons.

## First attempt, before any full-class search

The [protocol](plateau-protocol.md) specifies the samples, outcomes
and baselines. We [saved predictions](../solver/plateau-forecast.json)
before the first sweep. For each known target, try all 30 ways to
change a single parameter and all 420 ways to change exactly two.
Compute the smallest test count against this local competition on
each grid, then predict the last change from that sequence.

| First batch, 24 targets | Exact | Early | Late | Mean absolute error in grid steps |
| --- | ---: | ---: | ---: | ---: |
| Always first grid | 0 | 24 | 0 | 4.708 |
| One edit | 1 | 23 | 0 | 3.792 |
| Up to two edits | 3 | 20 | 1 | 3.042 |
| First adjacent equal full counts | 14 | 10 | 0 | 1.625 |

One step is a change of two in side length. The last baseline needs
full-class minima for a prefix of the sequence. It observes the second
equal count before declaring the first one the onset. It used 122 of
192 possible prefix grid evaluations in simulation. The full experiment
computed all 192 to find the ground truth.

The two-edit estimate also called the earlier seven-value block flat
at side 3. Its observed onset was 8. It matched the centered diagonal
at side 10, the last side in that short sequence.

### Why repeated counts can fool us

Two targets from the first batch have identical initial measurements.

| Zero-based case | 3 | 5 | 7 | 9 | 11 | 13 | 15 | 17 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 8 | 5 | 5 | 4 | 4 | 4 | 4 | 3 |
| 12 | 8 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |

A predictor seeing only those first three counts receives exactly the
same information in both cases. One answer must be wrong. Even four
consecutive fours proved temporary for case 10.

## Follow-up, using the rivals behind the count

When two consecutive minima equal k, take the rival networks used to
justify the earlier minimum. Those rivals differ from the target within
the smaller square. Re-evaluate only those networks and the target on
the 17×17 grid. Can fewer than k tests now distinguish them all?

* If yes, abstain. New inputs can expose several errors at once.
  The original evidence has lost its force. Other rivals could still
  require k tests.
* If no, forecast a plateau from the earlier side. Even with all future
  points available these rivals still require k tests. That proves a
  lower bound throughout the remaining sequence. Newly distinguishable
  rivals could push the true count higher.

We devised this [rule](plateau-followup.md) after seeing the first
sample. On those development cases it kept 12 correct forecasts,
discarded two correct ones and discarded all ten premature ones.
We then evaluated it once on the first repeat in each fresh case.

| Sample | Distinct behaviors | Constant draws | First repeat correct | Kept correct | Kept early | Abstentions | Prefix grids |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 19 | 8 | 14 | 12 | 0 | 12 | 122 |
| Follow-up | 18 | 10 | 12 | 12 | 0 | 12 | 124 |
| Nonconstant stress | 24 | 0 | 9 | 7 | 0 | 17 | 88 |

Ten of the follow-up's 12 retained forecasts were constants. That
prompted the [third sample](plateau-stress.md), which excludes constant
and previously seen output grids. The filter discarded all 15 premature
calls in that sample, along with two correct ones. Seven forecasts
out of 24 is 29% coverage. The selected sample, small number of calls
and shared architecture limit what this tells us about reliability.

These are simulated decisions on complete records. The filter reads
only the first repeat's earlier rivals and the known target. Discovery
shares a deduplicated catalog of candidate behaviors across grid sizes.
Prefix counts describe information requirements. They do not measure
runtime savings or the cost of resolving abstentions.

## Reproduction and evidence boundary

In the pinned Nix shell, run the following from the lab root.

```sh
make plateau-discover
make plateau
make plateau-transfer
```

The [first](../solver/plateau.json), [second](../solver/plateau-second.json)
and [stress](../solver/plateau-stress.json) files store one array per
target in seed order and one record per side. Each test indexes points
sorted by maximum absolute coordinate, then x and y. Rival identifiers
are base-three encodings of shifted parameters, first coefficient least
significant. The input checksums are local records. They have no external
timestamp. The follow-up filter was reformatted after its initial hash.
The syntax tree was checked unchanged before the second batch was scored.

1. [Discovery](../solver/plateau.rs) removes hidden-unit permutations
   and duplicate behaviors, then keeps inclusion-minimal disagreement
   sets. Python finds a suite hitting every disagreement and saves enough
   rival weights to rule out a smaller budget.
2. [Replay](../solver/plateau.py) recomputes the lower bound with a
   separate dynamic program over surviving rivals. Rust directly visits
   every ternary vector to check sufficiency without discovery reductions.
   When a rival agrees everywhere on a larger square, it agrees everywhere
   on its nested smaller squares. A shortened suite must yield a rival.
3. AnTT and core check target output grids against the signed Python
   evaluator. A flipped claim must fail. The Rust search, Python cover
   calculations and assembly of evidence remain trusted computations.
   The Rust discovery and replay share a scalar evaluator. This study
   uses no Verus proof of that implementation and makes no claim about
   compiled Rattle behavior.

## Can we confirm a forecast without solving every later grid?

After scoring, we [tested the earlier suites](../solver/plateau_transfer.py)
from the two follow-up batches against all ternary networks on 17×17.
All 19 retained suites worked unchanged. This extra check matters.
A network could agree on the entire smaller square and first disagree
outside it. Such a network never appears in the smaller lower bound.

The filter supplies a lower bound k even when all 289 points are
available. Each recorded rival already differs on the earlier grid,
so every intermediate domain still has to exclude it. The endpoint
check supplies a matching upper bound k using only earlier points.
Together they establish a constant minimum on every intermediate
domain containing the earlier grid and contained in the largest one.
The [interval follow-up](interval.md) checks this implication in AnTT.
The computational premises remain trusted. See also
the [block certificate](saturation.md).

For example, stress case 3 took 8 tests on 3×3, then 4 on both 5×5 and
7×7. Its four tests from 5×5 also sufficed on 17×17. The enlarged rival
sets still force four. This would let us skip solving for a new minimum
on 9×9, 11×11, 13×13 and 15×15. We did solve those grids to evaluate
the rule. No runtime advantage was measured.

Across the two follow-up batches, 19 of 48 forecasts survived. Of
the remaining 29, two would have been correct and 27 premature.
The endpoint check is still exhaustive for the final square. A reliable
prediction from the target weights alone remains open. See the
[score and replay log](../solver/plateau.log).
