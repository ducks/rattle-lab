# 07 ledger

From the repository root in nix develop run
```sh
python3 scripts/lab.py test ledger
python3 scripts/lab.py prove ledger
rewrite-in-rattle manifest examples/ledger/artifacts/proof-manifest.json
python3 scripts/lab.py plan ledger
```

## Evidence
Compared unbounded Python arithmetic and a minimum-spendable oracle. 375 field observations including zero, maximum, and overflow.

AnTT accepted conserve, bounded, accepted, overdraw, overflow. antt-core replayed the positive terms using nat.
Conservation holds over natural arithmetic. The bound theorem carries valid u32 inputs to valid outputs. Exact accepted balances and both rejection branches exclude the degenerate always-reject implementation.

Wrapping a full destination to zero fails. See checker.log. Temporary cache paths identify the historical run.
The diagnostics at the end are intentional negative controls.

## Implementation

The whole-program build with proofs enabled succeeded. The compiler
accepted the run contract in src/main.rt against specs/Lib.antt. The
implementation discharged its generated goals. The binary exited zero
with empty stderr and exact expected stdout for 375 observations.
See artifacts/binary.log for the compiler and executable identities and
docs/compiler.log at the lab root for the joint build. Compare that with
the 375 concrete equalities in the model replay. Reproduce with
make compare in the compiler environment described in docs/toolchain.md.

## Limits
Single pure transfer only. No proof of persistence, atomic IO or machine instructions. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
