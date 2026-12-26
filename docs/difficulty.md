# Can we tell how hard a repair will be?

The question here is whether the [hybrid](hybrid.md) will need more than
32 queries to the healthy network. A cap hit can mean the policy asked
inefficient questions or that 32 questions were insufficient for *any*
policy. A forecast cannot tell these apart.

## A warning before asking the reference

Run the **damaged** copy locally on the 289 allowed inputs. Warn if it
produces ten or fewer distinct answers and a single answer accounts for
at least 145 of them. The intuition comes from [single-point rivals](spikes.md).
A lot of identical answers can leave room for exceptions elsewhere.

This uses zero reference labels. It does cost 289 small evaluations
on a grid we can afford to enumerate. Larger domains would need a new
study. The warning is advisory and cannot accept a repair, skip a proof
or declare the task impossible.

## Why perfect prediction is impossible from the damaged copy alone

Take case 82 of the [earlier hybrid run](../solver/hybrid.json). The
damaged network always outputs −1. Parameter 7 (zero-based) is −3.
Suppose someone even tells you this is the parameter that changed.

| Possible original value | First two answers | Answer for (0, 1) | Question budget |
| --- | --- | --- | --- |
| 2 | −1, −1 | 5 | 14 sufficed |
| −2 | −1, −1 | −1 | At least 152 needed |

Both originals differ from exactly the same damaged network at exactly
the same position. The original trial used the first one. Its repair
passed the Rattle comparison, AnTT model check and independent
architecture exhaustion. We constructed the second one as a control.
AnTT and core [checked](../solver/difficulty-pair.log) that it outputs
−1 on the entire grid and rejected that claim for the first original.
The previously checked 152 separate single-point rivals for −1 then
give the lower bound. The argument combining these facts is by inspection.

As in the earlier lab, we limit repair edits to one but require agreement
against **all** bounded networks of this shape. If the verifier trusted
an edit limit on the healthy network, the lower bound would not follow.
The first two questions here are the hybrid's actual choices. A different
policy could distinguish these particular originals with (0, 1) first.

## Study design

The 130 development examples were the hybrid arms of two earlier runs.
We explored thresholds there. The selected rule caught 24 of 28 cap hits
and raised nine false alarms. The [protocol](difficulty-protocol.md)
fixed the rule, baselines and new seed before evaluating 60 fresh cases.
One coefficient changed per case, cycling through all 15 slots four times.
Invisible changes stayed in the sample.

A second forecast applies the same rule to the tentative one-edit repair
after the opening questions. The harness independently simulates the
opening, stores its labels, then runs the timed hybrid from scratch without
giving it either forecast. The audit checks that the simulated prefix and
the actual opening are identical. The extra replay is evaluation overhead.
Only the timed run's calls count toward the policy budget.

## Fresh results

On [60 new cases](../solver/difficulty.json), the zero-query rule flagged
15. Eight of those hit the 32-question cap (53.3%). Four of the 45
unflagged cases hit it (8.9%). That is a sixfold difference in this
sample. The median number of real answers spent, including capped cases,
was 32 with a warning and eight without.

| Warning rule | Cap hits caught | Missed | False alarms | Correctly clear |
| --- | ---: | ---: | ---: | ---: |
| Never warn | 0 | 12 | 0 | 48 |
| Only a constant damaged copy | 4 | 8 | 1 | 47 |
| Any output occurs at least 145 times | 10 | 2 | 18 | 30 |
| Both primary conditions | 8 | 4 | 7 | 41 |
| Primary conditions after opening | 8 | 4 | 4 | 44 |

The primary warning had 53.3% precision and 66.7% recall. It got only
one more binary decision right than never warning (49 versus 48). A
warning is useful for reserving extra budget if a miss is costly.
Automatically skipping flagged cases would have discarded seven real
successes. No policy change was tested.

The opening update used one to five reference answers, with a median of
two. Precision rose to 66.7% at the same recall. It cleared three false
alarms and caught two former misses, but missed two cases previously
flagged. The risk without a warning was 4/48 (8.3%).

For example, case 25's damaged copy produced 37 outputs. The opening
suggested a constant −3 after three answers. This switched the warning
on. In case 37 the damaged copy was constant, but a single answer of 67
at (−8, 2) pointed to a repair with 25 outputs. This switched the warning
off. The solver finished in 24 questions.

None of the 60 target weight vectors or 60 damaged vectors repeated
the corresponding development vectors. Identical behaviors can recur.
Three targets (23, 25 and 35) reproduced previously seen constant
functions. All three hit the cap. Excluding them in an exploratory
sensitivity check leaves six of nine hits caught with seven false alarms.
The frozen comparison includes all 60 cases.

### Proof checks and limitations

All 44 proposed repairs and four unchanged decisions agreed with the
healthy reference on all 289 inputs. The Rattle deep search selected the
same 44 edits. All 48 decisions passed AnTT model checks within the edit
budget and the independent Verus-checked Rust search across the bounded
architecture. No check failed or timed out. The remaining 12 attempts
reached the label cap without a decision. See the [trust boundary](exhaustion.md).

Among completions only, median combined AnTT and independent search
wall time was 9.76 seconds for the seven warned cases and 9.77 seconds
for the 41 clear cases. This exploratory comparison gives little reason
to use the warning to predict checker time. It excludes unresolved cases,
which never reached those checks. The sample is small and synthetic.
Results depend on the generator, architecture, damage model, policy,
query limit and host load.

## Reading the evidence

`before.distinct` counts the damaged network's different outputs.
`before.modal` counts occurrences of its most frequent output. The
Boolean `before.warn` is the zero-query forecast. The corresponding
second forecast and its input transcript are under `opening`. The
weights of the healthy target appear in the saved results so a reader
can audit them after the fact. They are never arguments to `predict`.

For a single request in the lab's JSON format, run from the pinned shell

```sh
python3 -m solver.difficulty_report --forecast solver/exhaustion-example.json
```

This reads only the 15 parameters under `base` for prediction. Run
`make difficulty-test` to audit the saved study and see the confusion
counts. It checks policy fingerprints, replayed fixtures, all labels,
grid parity, forecast timing relative to the transcript and proof input
identities. The audit cannot attest to the original runtime or check
proofs from their digests alone.

For fresh proof runs follow the [hybrid setup](hybrid.md#replay),
then run `make difficulty-pair` and `make difficulty`. New measurements
are written to `target/difficulty/results.json`. Timing and therefore
query selection can vary between hosts. The experiment reused the
Rattle executable identified by its digest in the results.
