# 08 capability

From the repository root in nix develop run
```sh
python3 scripts/lab.py test capability
python3 scripts/lab.py prove capability
rewrite-in-rattle manifest examples/capability/artifacts/proof-manifest.json
python3 scripts/lab.py plan capability
```

## Evidence
Compared Python set membership and a compiled Rust projection of the Ollo guard. 48 field observations including unrelated grants, unavailable worker and two unknown requests.

AnTT accepted grant, absent, unknown, readOnly, revoke. antt-core replayed the positive terms using nat.
Grant implies availability, membership, recognized request and absence of revocation. A query preserves its grant. A revoke clears the grant and denies this and the next request. readOnly extends the argument to repeated queries by reasoning outside the checker.

Authorizing a revoked worker fails. See checker.log. Temporary cache paths identify the historical run.
The diagnostics at the end are intentional negative controls.

## Implementation

The whole-program build with proofs enabled succeeded. The compiler
accepted the run contract in src/main.rt against specs/Lib.antt. The
implementation discharged its generated goals. The binary exited zero
with empty stderr and exact expected stdout for 48 observations.
See artifacts/binary.log for the compiler and executable identities and
docs/compiler.log at the lab root for the joint build. Compare that with
the 48 concrete equalities in the model replay. Reproduce with
make compare in the compiler environment described in docs/toolchain.md.

## Limits
Visibility of one tool is weaker than execution authority. Grant persistence, approvals and concurrency are outside the projection. The unconfined harness, source correspondence and environmental assumptions remain outside the functional theorem.
