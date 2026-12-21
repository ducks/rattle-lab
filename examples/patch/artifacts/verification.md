# 10 patch

From the repository root in nix develop run
```sh
python3 scripts/lab.py test patch
python3 scripts/lab.py prove patch
rewrite-in-rattle manifest examples/patch/artifacts/proof-manifest.json
python3 scripts/lab.py plan patch
```

## Evidence
Compared Ollo forward before and after versus an independent desired function. All 289 points including 12 visible rows. 153 unchanged and 136 repaired.

AnTT accepted budget, unchanged, repaired, bounded, beforeExact, afterExact. antt-core replayed the positive terms using nat.
Both records have the same fixed one-unit type. The parsed signed five-tuples map to the exact constants in the model. The checked Hamming distance is one. For every nonpositive gap the old and new costs are both zero. Positive gaps strictly increase cost to six times gap minus three. The maximum repaired cost is 93.

Both an unrepaired claim at gap one and a substituted scale in the afterExact equality fail. See checker.log. Temporary cache paths identify the historical run.
The diagnostics at the end are intentional negative controls.

## Implementation

The whole-program build with proofs enabled succeeded. The compiler
accepted the run contract in src/main.rt against specs/Lib.antt. The
implementation discharged its generated goals. The binary exited zero
with empty stderr and exact expected stdout for 289 observations.
See artifacts/binary.log for the compiler and executable identities and
docs/compiler.log at the lab root for the joint build. Compare that with
the 289 concrete equalities in the model replay. Reproduce with
make compare in the compiler environment described in docs/toolchain.md.
The wrong implementation also failed its return proof. See rejection.log and make reject-patch.

## Limits
The association is with parsed parameters under a fixed sign convention. No attestation of a deployed network, file signature, arbitrary architecture or learning procedure. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
