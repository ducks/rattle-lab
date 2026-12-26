# Is the last search worth it?

The [hybrid](hybrid.md) tries to shorten a complete list of questions in
two ways. First, remove one question at a time and keep the deletion if
the remaining answers still rule out every competing behavior. Then try
to find a smaller list, allowing different questions altogether. This
last step is an exact search for a minimum hitting set, with new rivals
added until the list suffices or the timer expires.

We compared the full policy to stopping after the first step. See the
[frozen protocol](deletion-protocol.md) and [all 60 runs](../solver/deletion.json).
The control uses the hybrid's own interruption handler at the call to
the optimizer. Only the optimizer boundary is instrumented, in an
isolated worker. Simulated questions never enter the real transcript.

| Outcome on 30 fresh cases | Full hybrid | Deletion only |
| --- | ---: | ---: |
| Checked repairs | 20 | 20 |
| Checked unchanged decisions | 4 | 4 |
| Query cap | 6 | 6 |
| Wrong proposals | 0 | 0 |
| Calls on 24 paired completions | 202 | 203 |
| Planning CPU seconds on all attempts | 214.59 | 177.47 |
| Summed planning wall seconds on all attempts | 220.80 | 182.11 |

The policies completed the same cases. Both reached the optimization
boundary on 17 pairs. The full policy used 112 questions on those pairs
and deletion used 114. The optimizer returned five times and was
interrupted twelve times. It saved one question each on cases 2 and 3.
The recorded time inside that search summed to 37.01 wall seconds.

Three additional one-question differences arose *before* either policy
reached the optimizer. The full policy used one fewer on case 10 and
one more on each of 12 and 18. Both workers used the last complete plan
available at six seconds. Scheduling affects how many deletions fit.
The one-call difference in the overall totals is therefore a poor
estimate of the optimizer's contribution.

The existing Rattle binary picked the expected edit for all 40 repairs.
AnTT checked all 48 proposed decisions against the one-edit model. The
independent Rust search verified with Verus accepted all 48 against the
bounded architecture. Exhaustive grid comparisons also matched. The
[trust assumptions](exhaustion.md) still apply.

Five capped targets are constant. The [single-point rivals](spikes.md)
explain why none of those five can be certified from 32 point queries.
The sixth, case 26, returns two values. This study leaves its minimum open.

For an application with inexpensive queries, this sample favors dropping
the final search. It does not establish the best policy when labels cost
more, or an optimal time budget.

## Replay

Use the Nix shell and the [hybrid toolchain setup](hybrid.md#replay).
Run `make deletion-test` to audit stored cases and proof input digests.
Run `make deletion` to repeat the experiment and proof checks. New
measurements go to `target/deletion/results.json`.
