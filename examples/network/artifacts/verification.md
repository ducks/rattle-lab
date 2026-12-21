# 09 network

From the repository root in nix develop run
```sh
python3 scripts/lab.py test network
python3 scripts/lab.py prove network
rewrite-in-rattle manifest examples/network/artifacts/proof-manifest.json
python3 scripts/lab.py plan network
```

## Evidence
Compared Ollo forward and independent gap formula. All 289 integer coordinate pairs, including both activation boundaries.

AnTT accepted behavior, range. antt-core replayed the positive terms using nat.
For gap below two the cost is zero. Otherwise cost is six times gap minus nine. Natural subtraction truncates negative values to zero. The two shifted products fit a byte, as does the maximum cost 87. Decode by subtracting cost from 2 in signed arithmetic.

A nonzero cost at gap one fails. See checker.log. Temporary cache paths identify the historical run.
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

## Limits
Specialized to one damaged neuron. Encoding, Python evaluator and signed decoding remain trusted. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
