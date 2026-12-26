# Removing the target edit bound

Suppose the candidate repair can change one weight, but every weight
of the unknown reference could differ. Can we accept a repair without
asking for every label?

**For an unrestricted black box, no in the worst case.** Take any
unqueried input i on a transcript consistent with the proposed output
function. A second oracle can return exactly the same answers and flip
only i to another legal value. An adaptive algorithm given those answers
follows the same path, fixing its random choices if necessary. It cannot
certify agreement for both oracles. In solver/Structure.antt the lemmas
sameTranscript and differentOracle check the pointwise construction.
This argument concerns exact acceptance. A single contradiction can
still rule out a proposal early.

**With a fixed architecture, sometimes yes.** For example the oneLabel
theorem covers every legal parameter array. Observing 1,857 at (8,8)
forces all 15 weights and biases to +3. Both second-layer activations
must reach 309 and both first-layer activations must reach 51. Equality
forces the coefficients at every layer. No distance from the damaged
weights appears in this theorem.

## Use the architecture guard

Use the [deep network format](deep.md) with just base and rows, as in
[adaptive verification](adaptive.md). Use trusted local files from the
repository root in the Nix shell.

```sh
nix develop
make structure-test
python3 -m solver.adaptive --guard architecture --check solver/structure-example.json
make solver-proof
```

The example revisits the [three-fault counterexample](refusal.md). The
two-edit guard returned keep. Architecture mode produces two networks
fitting both observations. They predict 0 and −3 at (−8,7). The optional
checker replays the two fits and the disagreement in AnTT and antt-core.
Append the true answer to rows and repeat. Neither prediction is assumed
to be true. Never apply a provisional answer from a query.

When multiple legal repair behaviors survive, the original adaptive rule
selects the next label. If none survives, the result is inconsistent.
If just one survives, the Rust helper searches for any network of this
shape with arbitrary legal weights that matches the same labels and
disagrees somewhere else. The Python caller independently evaluates
any witness and asks for the largest absolute disagreement, breaking
ties by grid order. Only an exhausted search permits keep or repair.
A timeout (30 seconds per search), crash or malformed answer must be
treated as inconclusive. At a label budget, abstain on remaining queries.

## Why this search is tractable on some cases

The reference class contains 7^15 = 4,747,561,509,943 assignments.
The algorithm enumerates a factored representation of the class. It
still evaluates local predictions on the entire 289-point grid. The
saving is in external oracle queries.

1. Precompute each of 343 possible first-layer nodes on the grid.
   Visit 58,996 unordered pairs with repetition. Swapping the nodes
   can be absorbed by swapping the input coefficients in each next node.
2. For a pair (h,g), reject it if two observations have identical
   activations and different labels. Also reject a label with magnitude
   above 18(h+g)+21. Each next activation is at most 3(h+g)+3.
3. The output is the sum of two terms of the form
   d max(0, ah+bg+c) and a bias. Subtract the first observed value
   from each observed vector to cancel the bias. Project differences
   linearly into arithmetic modulo 2^64. For each term, look up the
   complementary projected value among terms seen so far, including
   itself. Both downstream nodes have identical parameter domains.
4. Traverse all bin collisions. Recover the bias from the anchor and
   check its range, all observed predictions and the full grid exactly.
   A collision only adds work. Merge equal constant contributions
   after checking constancy across the grid. Skip constant sums for
   a flat proposal since a fitting constant cannot disagree elsewhere.

With the smaller alphabet −1,0,1 a Rust test independently enumerates
all 14,348,907 assignments for one ordered transcript. Both methods
find competing outputs after three labels and none after four. A second
test covers both signed extrema, identical terms and a forced witness.

## Paired pilot

With the bootstrapped compiler from docs/toolchain.md, run
`make solver-structure`. Compare target/structure.json with
solver/structure.json. Reuse a built solver and target/structure with
`python3 -m solver.structure_trials`. One run of the trial step took
53.70 seconds on the development host under concurrent load. See
solver/structure.log for the test transcript.

The first 15 cases of seed 418 plant one edit per index. They test
whether acceptance is possible under the wider reference class. Each
method starts with the same 17 randomly ordered labels. Continue to
32 with planner questions or the remaining random permutation. The
stopping rule is identical. Trace entries are zero-based positions in
the lexicographic grid after the initial sample. The six exploratory
cases from seed 417 are excluded.

| Label cap | Planner resolved | Random resolved |
| ---: | ---: | ---: |
| 17 | 3/15 | 3/15 |
| 24 | 8/15 | 3/15 |
| 32 | 9/15 | 3/15 |

Every resolved case returned a repair. The Rattle one-edit command
agreed on its identity and Python checked the full target grid. All
other cases still had competing behaviors. In the separate three-fault
corner case, the planner withheld acceptance at 32 labels. It had not
found the corner needed to prove refusal. The pilot makes no general
claim of query efficiency, optimality or success on trained networks.

## Trust boundary

AnTT checks the black-box construction, shifted output decomposition,
hidden-pair implication, one-label theorem and a concrete competing
pair. The negative control asks about an input where both networks
agree and must fail at result0. The pinned compiler and tool trust
from docs/deep.md applies. The fast Rust search is tested. For a keep
or repair with --guard architecture --check, the CLI additionally
requires the [source-verified exhaustion checker](exhaustion.md).
Run make verus-setup first for those decisions. The competing-pair
example above requires only AnTT and the ordinary Rust build.
The architecture guard
requires an exact integer 2-2-2-1 reference with coefficients in −3..3,
or equivalent grid behavior. For an unknown architecture use --guard grid.
