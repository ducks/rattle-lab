# Same answers, different tests

Take the [four-dot puzzle](threshold.md) from Zamaraeva's Example 5.
You know the pattern and want to show just enough answers to rule out
every other pattern your partner can draw. How much does the answer
depend on the rules for drawing?

For two straight cuts on the 4×4 grid, seven answers suffice. Give your
partner a tiny integer ReLU network and you need **all sixteen**. Pick
any dot and we have a network that flips that one answer while matching
the other fifteen. All sixteen of those networks give only zeros and
ones on the grid. The extra work persists even if you insist on binary
answers. This control was added after the initial search.

## Results

Each cell gives **individually required / minimum sufficient** test
counts. The first counts points in every sufficient set. The second
counts the fewest tests that together identify the target. These are
offline costs for a teacher who already knows the target.

| Grid | Block, two cuts | Block, ReLU | Diagonal, two cuts | Diagonal, ReLU |
| --- | ---: | ---: | ---: | ---: |
| 3×3 | 8 / 8 | 9 / 9 | 6 / 6 | 9 / 9 |
| 4×4 | 6 / 7 | 16 / 16 | 6 / 6 | 15 / 15 |
| 5×5 | 6 / 7 | 21 / 21 | 6 / 6 | 16 / 18 |
| 6×6 | 6 / 7 | 22 / 23 | 6 / 6 | 17 / 20 |

On the 6×6 diagonal the ReLU verifier needs 17 specific points plus
three further choices. A second sufficient set avoids all three chosen
extras. By contrast the six points needed for two cuts on the same
diagonal are the two ends and their four nearest off-diagonal neighbors.

These are eight paired comparisons across two handpicked families.
They give no population estimate, asymptotic law or estimate for
larger trained networks. Real half-plane intersections and bounded
ReLUs have different parameter restrictions. We make no assumption
that one class contains the other.

## What stayed fixed

For side n use column i and row j from 0 through n−1, with j increasing
upward. Put u = floor((n−2)/2) and v = n−2. Use x = i−u, y = j−v.
The block covers columns u and u+1 in the top two rows. The diagonal
covers i = j. On odd grids the block sits left of center. On 3×3 it
touches the left edge. Both classes get identical coordinates and
labels. Real half-planes absorb translation in their intercept, so
their enumeration uses the simpler indices i,j. The origin matters
for bounded network biases and shifts between sizes.

The network has two hidden layers of width two and an affine output.
All 15 parameters are integers in [−3, 3]. Every legal rival competes,
regardless of edit distance. Tests compare exact integer answers. Only
the extra 4×4 block control explicitly requires binary rivals.

Here is why both targets are available in both classes. For the block,
use scores 3x−2y−3 and −3x−2y. For the diagonal use i−j and j−i.
In either case the target is 1 exactly when both scores are nonpositive.
The first layer applies ReLU to each score. The second computes
ReLU(1 minus their sum) and zero. A positive integer violation costs
at least one, giving output zero. The last layer passes the result through.

## How the bounds meet

**Two cuts.** Normalize the coefficient of i to 1 for a positive
coefficient, and use complementary masks for a negative one. As the
slope b varies, the ordering of i+bj can change only at a tie. Try one
rational slope in every interval between possible ties, including both
unbounded intervals. Each prefix in the ordering is a half-plane.
A valid cut at a tie keeps or excludes the entire tied group, so its
mask persists under a small perturbation. Horizontal cuts also persist
for large absolute slopes. Include both constants.

Intersecting pairs yields 189, 1,620, 8,939 and 38,452 distinct
patterns respectively. The 4×4 masks match the [independent enumeration](threshold.md).
A rival differing at just one point forces that test. For rivals that
survive all forced tests, the lab's exact hitting-set search branches on
each possible disagreement until it finds the smallest number of
extra tests. Python checks the resulting suite against all patterns.

**ReLU lower bounds.** The [fixture](../solver/grid-comparison.json)
stores the rival weights. The [replay](../solver/grid_comparison.py)
computes each rival's disagreement set. After taking all forced tests,
it tries every choice of one fewer extra test than claimed. Every such
choice leaves a recorded rival. A smaller choice could always be padded,
so these witnesses rule out every smaller budget. AnTT and core check
140 concrete output grids, including eight targets. Python assembles
the claims and reasons about the resulting sets. A flipped model
claim must be rejected at result0.

**ReLU upper bounds.** The fast Rust search proposes suites. Separately
we specialize the lab's [architecture checker](exhaustion.md) by changing
the number of grid entries and the index-to-coordinate mapping in both
the specification and implementation. We rerun Verus on each generated
source. Each accepted suite excludes all differing bounded networks.
The first suite meets the lower bound. The intersection of all stored
suites equals the witnessed essential points, so every other point
can be omitted somewhere. We also remove one test from each shortest
suite and require rejection.

The checker hashes its first six observations. The initial sorted replay
timed out at 60 seconds on the 4×4 block. We interleave available labels
and spread the early points across the grid without changing membership
or the proof condition. We did not run a timing
comparison.

## Replay

Use the pinned Nix shell and [Linux Verus setup](exhaustion.md#reproduce).
The first command reruns the search and compares the fixture byte for
byte. The second checks the finite evaluations and combinatorial bounds.
The third independently checks ReLU sufficiency.

```sh
make grid-discover
make grid-comparison
make grid-exhaust
```

Indices are n·i+j. The first ReLU suite is sets[0]. The threshold plan
is stored separately. See the [run log](../solver/grid-comparison.log).
The geometric enumeration argument and Python glue are trusted. Verus
checks the specialized Rust source. AnTT checks model values. These
experiments make no claim about compiled Rattle code.
