# Verification matrix

Tier 1 remains in the pinned toolkit. In the lab shell use
`ls "$TOOLKIT/examples"` to find invert, stack, signal and digit. Their
separate manifests cover finite models. This table reports lab results.

| Tier / case | Difficulty and prerequisite | Source observations | Checked AnTT model | Rattle executable |
|---|---|---:|---|---|
| 2 / 05 search | Advanced. Induction, half-open intervals | 191 | Monotone inputs of arbitrary length, first hit, absence, bounds, structural termination, 173 concrete equalities | Passed |
| 2 / 06 ring | Intermediate. Queue representation | 240 | Twelve symbolic transition equations, including wrap, FIFO step, retained cells and rejection | Passed, value-only slots |
| 2 / 07 ledger | Intermediate. Unsigned arithmetic | 375 | Conservation, exact debits and credits, rejection identity and u32 bounds | Passed |
| 2 / 08 capability | Intermediate. Policy projection | 48 | Default denial, necessary grant conditions, read-only requests, revocation and next denial | Passed |
| 3 / 09 network | Advanced. ReLU and signed encoding | 289 | Piecewise response, bounds and entire integer grid | Passed |
| 3 / 10 patch | Experimental. Complete 09 first | 289 | Repair, preservation, one-edit budget, fixed record type, exact parameter association | Passed |

For 06 through 10 every observation also produced a checked concrete model
equality. These are field observations for multi-output operations. The two
neural experiments use the same 289 inputs with distinct expectations.
The Rust projection in 08 was compiled and run. No other source implementation
requires compilation. Passed means the pinned Rattle compiler accepted a proof-enabled whole
binary and its outputs matched the source observations. This includes
the normal compiler verdict under upstream assumptions. We did not perform
a separate bootstrap/recheck of the MIR-to-machine theorem. The proof
applies to run and its stated assumptions. Output formatting by main is
covered by comparison, not a formal IO specification.

## Reading an experiment

1. Read artifacts/contracts.md and original.py. Run check.py through
   `python3 scripts/lab.py test NAME` from the root. Look for independent
   ways to observe a wrong answer, such as a linear scan for binary search.
2. Compare specs/Lib.antt to the caller's contract. Property.antt contains
   the reusable theorems. The runner assembles both texts plus concrete
   equalities in a temporary project and checks it twice.
3. Read Reject.antt and the expected failure at the end of artifacts/checker.log.
   A parse failure or unavailable checker cannot satisfy a rejection control.
4. Inspect src/main.rt and proofs/Lib.antt. The default tactic and
   search invariant supply proofs of generated obligations. The log records
   the separate compiler verdict.
   The binary harness inserts literal calls into main in a temporary copy.
5. Compare artifacts/verification.md with proof-manifest.json in the same
   directory. Model parity means only the cited tested domain. An independent
   input-to-model translation and proof review remain necessary.

Search illustrates why tests alone cannot cover every length. Ring separates
payload-independent transitions from a few concrete bytes. Ledger demonstrates
why preservation alone permits the useless always-reject function. Capability
shows why a grant and availability must both be present. Network and patch
show how a mathematical contract can refer to a particular parameter edit.
