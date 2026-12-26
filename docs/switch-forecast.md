# When to trust the group forecast

**The switch led on both fresh panels when we averaged over tied
questions.** Its actual frozen picks tied the pair rule at 16 successes
out of 48. The gap on the second panel was small enough that the scoring
distinction matters.

## Rule and test

The [previous experiment](group-forecast.md) suggested that solving a
small version of the whole testing problem helped most when it predicted
a strict saving. We froze that idea, both panels, and the scorer in
`5084594` before full discovery. See the [protocol](switch-forecast-protocol.md)
and [predictions](../solver/switch-choices.json).

Start with the 450 networks that differ from the target in one or two
parameters. Ask how many tests are needed to distinguish all their wrong
answers on the 7×7 grid. Try each of 240 outside questions on the 17×17
grid, counting the new question in the budget.

* If the best local solution saves at least one test, use the group
  rule's choice.
* Otherwise pick the point catching the most individual error patterns
  under the earlier single rule.

Each method gets one guess. To succeed, the point plus some rearrangement
of old questions must determine every old answer in fewer tests against
the full ternary family. The 239 unasked outside points are out of scope.
All targets had distinct nonconstant 17×17 behaviors absent from the
earlier forecast cohorts.

## Results

If two of five equally rated points work, the rule earns 0.4 expected
successes on that target. We sum these fractions before rounding. The
frozen pick is a separate yes or no. The last column shows its totals.

| Rule | A expected | B expected | Total expected | Frozen hits A + B |
|---|---:|---:|---:|---:|
| Switch | 9.35 | 8.48 | 17.82 | 8 + 8 = 16 |
| Always group | 7.85 | 7.32 | 15.17 | 8 + 7 = 15 |
| Pair | 7.75 | 8.19 | 15.95 | 7 + 9 = 16 |
| Always single | 8.00 | 7.79 | 15.80 | 6 + 7 = 13 |
| Randomly assign the same number of group calls | 7.97 | 7.73 | 15.71 | — |
| Uniform over all 240 points | 4.12 | 4.79 | 8.91 | — |

A saving was possible for 17 targets in A and 16 in B. All other targets
remain in the denominator. The switch used group five times in A and
three in B. The matched random control allocates those same numbers
without consulting the forecast. The switch gained about 2.12 expected
successes over this control across 48 targets.

Of eight group calls, seven had a saving available and six frozen
choices succeeded. Of 40 fallback calls, 26 had a saving available
and ten frozen choices succeeded. A local zero is a poor reason to
stop looking. The two branches handled different cases, so their raw
hit rates cannot tell us how one rule would do in place of the other.

The switch met the predeclared comparison on these panels. Its lead
over the pair rule in B was only 0.28 expected successes. With eight
group calls and two panels we cannot establish a general advantage.
The switch still computes the group score on every target. This experiment
does not measure a speedup.

## One target went from 24 questions to seven

Panel A, zero-based index 11, is unusual. Target 1106112 gives the same
answer (−1) everywhere on the old grid. At (−3, 7) it gives 0.

On the old grid every perimeter point is necessary. For each one there
is a different rival whose only mistake is there. An adversary can pass
all 48 other questions and still be wrong. The 24 perimeter tests together
suffice. The switch picked (−3, 7), leaving just six old questions to ask.

```text
           Old grid                 With the new question
 y = 7                              + . . . . . .
       ...
 y = 3     o o o o o o o            o o o . . . o
     2     o . . . . . o            . . . . . . .
     1     o . . . . . o            . . . . . . .
     0     o . . . . . o            . . . . . . .
    −1     o . . . . . o            . . . . . . .
    −2     o . . . . . o            . . . . . . o
    −3     o o o o o o o            . o . . . . .
           x = −3 to 3              x = −3 to 3
```

Six rivals still give the right answer at the new point. Each is wrong
somewhere on the old grid and no old question catches two of these six.
By counting, the six remaining old tests are necessary **given this
outside choice**. A different point can do better. In this case the
pair rule's frozen choice (−5, 7) worked with five old questions, six in total.
The forecast objective awards either shortening one success.

## Replay and trust

Run `nix develop`, `make switch-forecast` and `make check`. The
[records](../solver/switch-results.json) use the same point IDs as
[the group study](group-forecast.md), with the outside point first in
each suite. The [log](../solver/switch-forecast.log) gives both panel
results, replay counts and the AnTT source digest.

* The [scorer](../solver/switch_score.py) reuses the earlier Rust
  discovery and Python minimum search. The switch takes its entire
  tied set and frozen choice from one of the existing rules. Direct Rust
  enumeration checked all 35 distinct successful selections across the
  rules against all 14,348,907 vectors apiece. The [unit controls](../scripts/test_switch_forecast.py)
  exercise strict positivity, tie averaging and the matched random control.
* The [post-hoc example](../solver/switch_audit.py) uses AnTT and core at
  the [pinned revision](../repair/revision) to check the target answers,
  24 single-point errors and six surviving rivals with disjoint errors.
  AnTT rejects a zero-error claim. Counting is by hand. Rust separately
  checks both sufficient suites. The model checks do not establish
  correctness of the executable search or the forecast scores.
