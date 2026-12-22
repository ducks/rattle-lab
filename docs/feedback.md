# Can checked counterexamples guide bounded repair?

In this offline experiment **both search policies solved the same 94 of
120 evaluation networks**. Neither repaired the remaining 26. The policy
with an extra checked observation preserved more individual outputs on
failed proposals. A regression still disqualifies a patch.

| Split | Feedback | First try | Within three | Attempts | Preserved | Regressions |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Practice | Visible | 60/120 | 90/120 | 214 | 13,800 | 291 |
| Practice | Witness | 60/120 | 91/120 | 214 | 13,815 | 276 |
| Evaluation | Visible | 60/120 | 94/120 | 214 | 13,721 | 251 |
| Evaluation | Witness | 60/120 | 94/120 | 214 | 13,750 | 222 |

Preservation counts previously correct grid points on the last proposal
for each network, including rejected proposals. All one-edit cases passed
on the first try. For two edits, each arm solved 10, 11 and 13 of 20
evaluation cases at widths one, two and three respectively. No proposal
passed the twelve public tests and failed the full specification. Ollo
selects uniquely identifiable cases. An independent exhaustive search
over legal edits recovered all 240 exact targets from the visible rows.
This benchmark gives a strong solver little room to benefit from feedback.

## Replay

Run in nix develop at the lab root. Only the second command needs a
trusted local clone of https://github.com/ducks/ollo containing the
commit in repair/record.json. No model credentials or provider calls.

```sh
make feedback
make experiment OLLO=../ollo > /tmp/rattle-trials.json
```

The smoke test uses the public fixture. The full run archives the pinned
tests in a private temporary directory, invokes only Ollo's generate mode
and validates the complete seed-410 cases digest before scoring. The
checkout stays untouched. Keep answer files and generated proof terms
private. The JSON contains attempt counts and scores without arrays or
held-out labels. Compare results and proof_sha256 with repair/record.json.
The digest covers one header followed by the ordered claims per round,
independent of batch size. Times vary. The recorded run took 91.893 seconds
after generation and the false-claim control, including 80.283 seconds
inside checker batches. Tokens are unavailable and provider cost is zero.

## Protocol

The deterministic agent receives the damaged weights, budget, visible
input/desired-output rows and its own guesses. It expands all single
coordinate changes from the base and previous guesses, skipping repeats
and out-of-budget moves. It minimizes wrong rows, then total absolute
error, then the weight tuple. The evaluator alone owns the target.
Both arms can recompute all visible errors. After a miss the witness arm
also receives the lexicographically first fresh failing input and desired
value, only after AnTT and core replay confirm the disagreement. A shared
claim is checked once per round. Checker failure aborts scoring.

This is an intervention on Ollo's original protocol. It exposes additional
labels to one policy and cannot isolate the value of proof from the value
of information. The policy is ordinary trusted Python in the evaluator
process. It has no sandbox against malicious code. This run measures
neither LLM behavior nor autonomous theorem writing.

## What the verdict means

Python enforces the exact array length, integer range and edit budget.
It evaluates every proposal on all 289 inputs using ollo/forward.py.
The generator emits closed AnTT terms for the exact edit distance and
either full grid agreement via all_below or a single counterexample
including both output values. The candidate folds the input shift into
the affine bias. The reference cancels each shift separately. Inputs
are shifted by 8. Each activation is at most 51, each contribution has
magnitude at most 153, and adding 462 makes every result nonnegative.
The reference allocates 153 per unit before natural subtraction.
These encoding arguments and the mapping from arrays to terms remain
trusted. The smoke test requires a specific type mismatch when a wrong
output bias is claimed correct. The same control runs before the full suite.

AnTT checks each fresh project and antt-core replays with native nat.
The proof concerns a bounded model. There is no generated Rattle binary
or verified compilation for these 240 tasks. See examples/patch for the
separate linked proof and negative return control on the public fixture.
