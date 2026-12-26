# A second hidden layer can split a repair interval

A one-weight edit can now affect two downstream ReLUs with opposite
slopes. Take h = max(0, wx + 2), ignore y, then compute
max(0, h − 2) + max(0, 2 − h). At x = 1 both w = −1 and w = 1 give
the requested output 1. The intervening w = 0 gives 0. AnTT checks
all three substitutions in solver/Deep.antt. A single interval cannot
represent this set. That invalidates a direct reuse of the shallow
solver's interval representation for arbitrary first-layer edits.

## Reproduce

Use the Linux environment in docs/toolchain.md. The model checks and
unit tests run without a compiler bootstrap in the default Nix shell.

```sh
nix develop
make solver-proof
python3 -B -m unittest scripts.test_deep
export BOOTSTRAPPED_ROOT="$(nix build ../rewrite-in-rattle#compiler --no-link --print-out-paths)"
make solver-deep
cat target/deep.json
echo '{"base":[-3,0,2,0,0,0,1,0,-2,-1,0,2,1,1,0],"edits":1,"rows":[[1,0,1]]}' >target/valley.json
target/solver-build/bazel-bin/solver/solver deep target/valley.json
```

The answer has index 0 and shifted value 2. Subtract 3 to get −1.
Adding [3,0,3] to the rows forces the later solution +1 at that index.
The driver returns JSON null for a miss. The public controls include
contradictory labels, an unreachable label, the two examples above and
both output extrema. After building, run just the experiment with
`ulimit -c 0 && python3 -B -m solver.deep`. Invalid inputs may trap.

## Contract

Use the same trusted local JSON subset as docs/solver.md. The deep
command requires exactly 15 integers in −3..3 and exactly one edit.
Each consecutive triple contains two incoming weights and one bias.
The first two triples consume (x,y), the next two consume both first
layer outputs and the last consumes both second layer outputs. Apply
ReLU after each hidden node and leave the scalar output linear.
Provide 1 to 289 integer triples [x,y,label] with x,y in −8..8 and
label in −1857..1857. Search by increasing zero-based index, then
increasing signed replacement, excluding the current value. Return the
first change fitting every row. This bounded search has 90 candidates.
There is no training, floating point or two-edit deep mode.

The shifted evaluator uses weights plus 3 and inputs plus 8. For
nonnegative inputs a,b the dense operation adds the shifted dot product,
shifted bias and output offset, then subtracts 3a + 3b + 3 with a floor
at zero. With zero offset this implements ReLU. The first layer reaches
at most 51, the second at most 309 and the signed output magnitude at
most 1857. Adding 1857 before the final subtraction prevents clipping.
The shared JSON reader uses an offset of 38253, hence the extra 36396
in the row comparison.

## Evidence and limits

| Claim | Evidence |
| --- | --- |
| Bounds, disconnected example and both directions of the row test for arbitrary prefix length | AnTT and core replay of Deep.antt with specs/Lib.antt |
| Total dense and deep evaluators implement the shifted specification | Proof-enabled Rattle build |
| On return deep_fits agrees with the row fold for complete triples | Rattle loop invariant, deepSound and deepComplete for the model |
| Altering the second node or accepting every candidate violates the contracts | Two compiler rejections in solver/binary.log |
| First edit returned, misses and request handling | Executable comparisons with an independent signed Python oracle |
| A concrete regression agrees on all 17 labels and disagrees elsewhere | model.py generates four checked equalities from solver/deep.json |

The trusted base includes the encoding and specification choices, the
pinned research compiler and AnTT tools including native natural numbers,
and the host runtime. The signed oracle is test infrastructure. There is
no proof of outer traversal, JSON parsing, successful allocation,
assertion freedom in the driver, I/O or compilation. See the revision
and evidence identities in solver/proof-manifest.json, solver/model.log,
solver/binary.log and solver/deep.json.

## What the experiment found

With seed 410, generate a fresh uniform random integer network for each
of 20 repetitions at each of 15 damage positions. Replace that weight
uniformly with one of the six other values. Use the same shuffled grid
prefixes for each trial's three label budgets. The executable receives
only the damaged network and supplied rows. A signed Python enumeration
agreed with all 900 answers. The original parameters are always a legal
solution by construction. The question is which solution comes first.

Of 300 changes, 235 changed at least one grid output and 65 were invisible
on the entire grid. Score exact recovery and agreement on all 289 points
separately. For 289 labels the full-grid score is an in-sample control.

| Labels | Exact weights among 235 visible | Grid match among 235 visible | Grid match among 65 invisible | Grid matches overall | Skip if already fitting |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 77 | 78 | 38 | 116 | 142 |
| 17 | 211 | 220 | 56 | 276 | 283 |
| 289 | 224 | 235 | 65 | 300 | 300 |

The last column is an exploratory offline comparison chosen after seeing
the failures. Leave the base alone when it already fits all supplied
rows, otherwise use the same returned repair. At 17 labels this prevented
nine regressions and lost two successful repairs. Nine visibly damaged
bases already fit that sample. The executable still requires a change.

In zero-based trial 6 the first weight changed from −1 to −2 during
repair. Both networks match the 17 labels. At (−1,−3) the original base
gives −2 and the repair gives 1. The model checks those values. Python
independently checks the base against the undamaged target over the grid.

These are paired observations on one synthetic distribution with fixed
ordering. A different choice of first fitting edit could change the
results. This study gives no estimate for trained models or other shapes.
A follow-up could choose distinguishing inputs before changing an already
fitting network and compare on fresh seeds under a fixed query budget.
