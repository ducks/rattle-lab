# 05 search

From the repository root in nix develop run
```sh
python3 scripts/lab.py test search
python3 scripts/lab.py prove search
rewrite-in-rattle manifest examples/search/artifacts/proof-manifest.json
python3 scripts/lab.py plan search
```

## Evidence
Compared bisect_left and linear scan. 191 source tests. 173 closed equalities for lengths up to 16. Longer arrays of 31, 128 and 1025 elements only enter source and candidate suites.

AnTT accepted bounds, partition, sound, first, monotone, completeOrder and cutLaw. antt-core replayed the positive terms using nat.
For every natural length n, f restricted to indices below n is monotone. Fuel n bounds recursion. partition classifies both sides of the cut. sound bounds the answer and checks hits. first puts the answer no later than any match, ruling out a miss if any match exists.

Selecting index one for two identical keys fails. See checker.log. Temporary cache paths identify the historical run.
The diagnostics at the end are intentional negative controls.

## Implementation

The whole-program build with proofs enabled succeeded. The compiler
accepted the run contract in src/main.rt against specs/Lib.antt. The
implementation discharged its generated goals. The binary exited zero
with empty stderr and exact expected stdout for 191 observations.
See artifacts/binary.log for the compiler and executable identities and
docs/compiler.log at the lab root for the joint build. Compare that with
the 173 concrete equalities in the model replay. Reproduce with
make compare in the compiler environment described in docs/toolchain.md.
See docs/repair.md for the failed attempt, input-order equivalence and decreasing loop measure.

## Limits
The general proof models total index functions. Concrete model comparisons exclude the 18 longer inputs. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
