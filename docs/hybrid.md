# A time limit for planning confirmation questions

In the [ten-case pilot](pilot.md), the original optimizer found a plausible
repair quickly and sometimes spent the rest of its time deciding how to
confirm it. The hybrid keeps a usable list of questions as it works. It
can stop trying to shorten that list without losing the answers it already
has.

## How the handoff works

1. Start empty. Ask the original minimax questions until one permitted
   behavior remains under a zero-or-one-edit assumption.
2. Predict how the previous architecture policy would challenge that
   behavior. This simulation uses the proposal's own predictions. Only
   calls to the reference count as observations.
3. Once the simulated list rules out every rival according to the fast
   search, save it. Try deleting redundant questions and then run the
   frozen cover optimizer. Replace the saved list only with a complete
   shorter one. The opening stays fixed.
4. After six wall seconds, use the best complete list available. If
   there is none, or the initial simulation needs more than 32 calls,
   resume the previous policy on the actual observations. A contradictory
   confirmation stops the proposal.
5. Recheck the actual observations with the architecture guard. If a
   rival still fits, ask another question within the original budget.
   Independent verification is a separate step.

The timer never interrupts a reference call. Linux workers restore the
outer deadline after speculative planning. Time spent planning still
counts toward the 45-second per-arm limit. A fast search miss alone
cannot pass the final checks.

## Development controls

On the earlier timeouts, cases 4 and 5 reached the 32-call cap without
a proposal. Case 6 used its saved plan and finished with five questions.
The previous policy took eight on this case. The compiled Rattle search
returned the same repair, AnTT checked the permitted-edit model and the
Verus-verified Rust search established agreement across the architecture.
See [development evidence](../solver/hybrid-dev.json). These development
cases do not contribute to the fresh comparison.

## Fresh planning results

The hybrid and previous architecture policy reached proposals on the
same 78 of 100 cases. Each spent all 32 questions without a proposal
on the same remaining 22. None hit the outer wall limit. The time limit
changed how many questions were asked, with no improvement in coverage
on this sample.

| Cost | Hybrid | Previous |
| --- | ---: | ---: |
| Reference calls on 78 paired proposals | 752 | 899 |
| Reference calls including all 22 capped pairs | 1,456 | 1,603 |
| Planning seconds summed over paired proposals | 638.7 | 305.7 |
| Planning seconds summed over all attempts | 874.6 | 457.6 |
| Planning CPU seconds summed over all attempts | 687.3 | 334.4 |

The hybrid asked fewer questions on 51 paired proposals, tied on 27 and
asked more on none. The 147 calls saved represent 16.4% of calls on
paired proposals and 9.2% across the full run. Case 68 had the largest
reduction, from 23 to 11 calls. The totals exclude checking costs.
Workers overlapped on a shared host. A wall-time limit makes these
observations sensitive to competing CPU load.

| Hybrid path | Cases | Proposals | Calls saved |
| --- | ---: | ---: | ---: |
| Finished refinement | 12 | 12 | 34 |
| Used saved plan at time limit | 53 | 53 | 113 |
| Resumed previous policy | 35 | 13 | 0 |

All 35 fallback transcripts matched the previous policy exactly. These
groups were selected by the planner's progress. Comparing them does
not isolate a causal effect of the cutoff. A useful next control would
stop after bounded deletion and omit exact cover, then measure both
calls and CPU on fresh cases.

Of the 22 capped pairs, 16 had planted edits that changed no grid
output. Twelve targets were constant across the grid. These categories
overlap. An unchanged network can still be hard to certify because
another network may disagree at a single unobserved input. The experiment
covers one-edit damage and truthful answers within this small architecture.
It says little about unbounded inputs, multiple faults or noisy labels.

## Evidence and cost of checking

Both arms completed the same 75 repairs and three unchanged decisions.
Across the [200 saved runs](../solver/hybrid.json), all 156 proposals
matched the target on all 289 inputs. These are paired decisions on 78
different cases. No wrong proposal or failed proof check was observed.

- All 150 repair replays with the existing Rattle binary selected the
  expected edit. Keeps bypassed this edit-only comparison.
- All 156 AnTT checks established agreement with fitting zero-or-one-edit
  models. All 156 independent architecture checks established agreement
  with every fitting bounded network. The Verus build reported 43 verified
  checks and zero errors. [Scope and assumptions](exhaustion.md) apply.
  This evidence does not establish verified compilation.

| Verification cost per completed case, median | Hybrid | Previous |
| --- | ---: | ---: |
| AnTT seconds | 5.26 | 5.14 |
| Independent search seconds | 8.54 | 6.48 |

The highest recorded process RSS during planning was 30.3 MiB. The
verification workers recorded up to 208.6 MiB. RSS is the greater of
worker and child high-water marks, excluding the shared verifier build
and dependencies already built. It does not measure total host use.

The hybrid spent about 417 more cumulative planning seconds to save 147
calls. Verification added about 202 more cumulative seconds relative to
the previous policy. If each external answer adds serial latency, the
observed break-even point would be roughly 4.2 seconds per answer,
ignoring parallelism, the 45-second deadline and changes in host load.
Actual oracle responses
in this experiment were cheap local calculations. A time-sensitive
application with similarly cheap labels would favor the previous policy.

## Replay

The [protocol](hybrid-protocol.md) fixes the policies, seed, workload and
limits. Source checksums cover the original search, the hybrid, the
comparison harness and the protocol. The local runs reused the Rattle
binary identified by its SHA-256 digest in the evidence.

In the pinned Nix shell, run `make hybrid-test` for the offline audit.
It recreates the fixtures, checks the query traces and expected outputs,
recomputes input digests and tests failure paths. This checks consistency
of the records. Fresh execution is required to repeat the proof checks.

For a full local replay on Linux x86-64, follow the [toolchain guide](toolchain.md)
and the [independent checker setup](exhaustion.md).

```sh
rustup toolchain install 1.100.1 --profile minimal
make verus-setup
make solver-compare
make hybrid
```

The output is `target/hybrid/results.json`. To replay the development
timeouts separately use `python3 -m solver.hybrid_trials dev`. Load,
CPU speed and scheduling can change which plan fits the time budget.
This is a timed comparison. Replays can produce different question
sets even with the same seed.
