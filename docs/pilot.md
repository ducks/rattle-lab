# Ten new networks with the frozen planner

The [protocol](pilot-protocol.md) fixed the generator, caps and comparisons
before the first label was read. The [recorded evidence](../solver/pilot.json)
retains every arm, including unfinished trajectories. There was no retraining,
policy adjustment or case replacement. All methods saw the same damaged
parameters. Only the evaluation harness knew the target. Each actual label
request appears in the trace. Simulated predictions cost computation but no
reference calls.

## Observed query counts

IDs are zero-based. The three online methods started from zero labels.
A cap means 32 answers were used without resolving the case. A timeout
means the 45-second wall limit expired. Counts in parentheses are partial.

| ID | Planner | Previous | Random | Changed grid outputs |
|---:|---:|---:|---:|---:|
| 0 | 9 | 14 | cap | 133 |
| 1 | 11 | 15 | cap | 31 |
| 2 | 6 | 9 | cap | 46 |
| 3 | 7 | 11 | cap | 205 |
| 4 | timeout (4) | cap | cap | 0 |
| 5 | timeout (1) | cap | cap | 0 |
| 6 | timeout (1) | 8 | 12 | 136 |
| 7 | 9 | 14 | cap | 7 |
| 8 | 7 | 12 | cap | 289 |
| 9 | 4 | 5 | cap | 159 |

The final column compares damaged and target behavior over the entire grid.
The planted edits in cases 4 and 5 had no visible effect. Their targets
produced only two distinct outputs and one distinct output, respectively.
These cases still require ruling out other behaviors. Case 6 is a separate
failure. Both baselines finished and the planner spent its remaining time
computing after one answer.

On the seven shared completions the planner saved 27 of 80 questions
(33.75%). It asked fewer questions in each pair. The previous policy
finished one additional case. Random sampling only completed case 6, so
there is no paired question saving to estimate against random sampling
for the planner. Fewer questions alone would hide the lost completion.

## Cost and scope

Across those same seven pairs the planner spent 54.10 seconds choosing
questions and resolving proposals versus 10.40 seconds for the previous
policy. Summing per-arm elapsed time over all ten gives 189.10, 18.59 and
16.27 seconds for planner, previous and random. These sums include failed
attempts. Jobs overlapped. They are not end-to-end elapsed time.
Three planning workers and two subsequent checking workers ran locally.
The pilot records wall and CPU seconds and the larger of worker and
child peak RSS in KiB. Memory is a running high-water mark per worker,
so later stages can inherit earlier peaks. It excludes aggregate host
memory. Hardware, scheduling and caches affect timeouts.

This pilot tests ten seeded integer networks, one edit in each of slots
0 through 9. It omits the final five slots, multi-edit damage, noisy
oracles and larger architectures. Every trial admits at least one legal
solution. Timeouts and budget stops say nothing about the ability to
reject impossible repairs. No statistical claim about unseen populations
follows from these ten cases.

## Verification and interpretation

All 16 proposals across eight distinct cases matched their respective
target on every input. Each of the 16 also cleared the following gates.

- The existing compiled Rattle deep search returned the same edit.
- AnTT checked the selected network's agreement with every fitting
  zero-or-one-edit proposal. This is a model claim.
- The independent Rust search, verified with Verus, ruled out disagreeing
  fits across the full bounded architecture. See the [exact statement and
  trust boundary](exhaustion.md). Compilation remains trusted.

No incorrect proposal was accepted. The 16 observations are correlated
because multiple policies can solve the same case. Three planner runs
timed out and eleven baseline runs hit their question cap. There were
no explicit refusals.

Across 16 proposals the median AnTT replay took 3.23 seconds and
independent exhaustion took 4.81 seconds. The shared Verus build took
2.79 seconds, with 43 verification results and zero errors. Peak recorded
RSS was 43.6 MiB for planning including optimum search, 209.5 MiB during
proposal checks and 380.2 MiB at build time. These are process statistics
for this pilot with the existing binary, excluding Rattle bootstrap.

The offline optimum search completed on three of seven attempted targets.

| ID | Planner | Exact minimum | Extra questions |
|---:|---:|---:|---:|
| 0 | 9 | 8 | 1 |
| 7 | 9 | 9 | 0 |
| 8 | 7 | 7 | 0 |

For each minimum, finite Python enumeration ruled out all smaller
question sets using explicit rivals. Independent exhaustion confirmed
sufficiency. See [how the lower bound works](questions.md). Cases 1,
2, 3 and 9 exceeded the separate 30-second limit. No optimum was
attempted on cases 4, 5 or 6. The completed subset may favor easy cases.

### What to test next

A post-run diagnostic reapplied the unguarded single-edit decision to
the saved timeout prefixes. Cases 4 and 5 yielded keep, case 6 yielded
repair, and all three predictions agreed with the target on the full
grid. This comparison uses evaluation access to the target. None counts
as a certified result. The bottleneck arose after narrowing the repair
class to one behavior, before obtaining the remaining confirmations.

Before a larger trial, compare a separate policy that limits planning
time and switches to asking the previous policy's next distinguishing
question. Preserve observations and all proof gates. Use a new seed
after freezing that policy and keep this pilot as development evidence.

## Reproduction

Use the lab's pinned Nix development shell on x86-64 Linux. Run
`make pilot-test` to validate the saved evidence. This checks fixtures,
recomputes the oracle grid with an independent layer traversal,
compares the checker and AnTT input digests, and repeats completed
finite lower-bound computations. It cannot authenticate the original
machine or replace a fresh proof run. The test suite also mutates a
label, swaps evidence and drops a record to check rejection.

For a new local replay, use the [Rattle build prerequisites](toolchain.md)
and [Verus setup](exhaustion.md). The original pilot reused the lab's
existing Rattle executable, whose digest is in the report.

```sh
rustup toolchain install 1.100.1 --profile minimal
make verus-setup
make solver-compare
make pilot
```

New measurements go to `target/pilot/results.json`. The source snapshot
and protocol checksums are checked before replay. A result marked
`unchecked` in the replay summary lacks at least one required gate.
The first planning run used a catch-all exception recorder. Lint cleanup
narrowed this to expected tool and evaluation failures. The run recorded
only normal completions, timeouts and query caps. The tagged policies
and their search code stayed unchanged.
