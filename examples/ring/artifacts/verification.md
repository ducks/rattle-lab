# 06 ring

From the repository root in nix develop run
```sh
python3 scripts/lab.py test ring
python3 scripts/lab.py prove ring
rewrite-in-rattle manifest examples/ring/artifacts/proof-manifest.json
python3 scripts/lab.py plan ring
```

## Evidence
Compared physical slots and a logical Python queue. 240 field observations over all six head/count shapes, two operations and selected payloads.

AnTT accepted empty0/1, full0/1, start0/1, append0/1, drain0/1, shift0/1. antt-core replayed the positive terms using nat.
Each equation gives all fields for symbolic cells and input. The head selects the oldest cell. append1 places the new tail in slot zero without losing the oldest. shift1 emits the oldest and wraps the head. Read the twelve equations as a complete transition table.

Keeping head one after a pop fails. See checker.log. Temporary cache paths identify the historical run.
The diagnostics at the end are intentional negative controls.

## Implementation

The whole-program build with proofs enabled succeeded. The compiler
accepted the run contract in src/main.rt against specs/Lib.antt. The
implementation discharged its generated goals. The binary exited zero
with empty stderr and exact expected stdout for 240 observations.
See artifacts/binary.log for the compiler and executable identities and
docs/compiler.log at the lab root for the joint build. Compare that with
the 240 concrete equalities in the model replay. Reproduce with
make compare in the compiler environment described in docs/toolchain.md.

## Limits
Capacity fixed at two. FIFO follows by inspecting the one-step equations. No mechanized trace induction, aliasing or executable memory safety claim. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
