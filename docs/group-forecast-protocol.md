# Does solving the local problem help?

Freeze both panels before any full-family discovery. Draw ternary targets
using Python Random seeds 2026122602 and 2026122603 respectively. Keep
the first 24 nonconstant 17×17 behaviors in each, excluding repeats across
both panels and the three plateau batches and pair forecast cohort.
No filtering on local score, ties or outcome.

Each target gets 450 one- and two-parameter neighbors and one question
among 240 points outside 7×7 within 17×17. Reuse the two rules from
the pair study exactly. Use index 100 through 147 for their tie shuffles
and share each shuffle across rules.

For the group rule, compute the fewest old questions that distinguish
all neighbors wrong anywhere on 7×7. For each outside point, remove
the neighbors caught there, then find the fewest old questions covering
the rest. Score the reduction in questions including the cost of one
outside test. Maximize the reduction even when no positive gain is
predicted. Keep old-visible differences before reducing supersets.

Success means the chosen point plus any rearrangement of old questions
can resolve the original grid with strictly fewer total tests against
the full ternary family. The point must be asked. Reuse the previous
savings oracle and replay successful selected suites by direct enumeration.

Primary comparison is expected successes under uniform choice among
each rule's best-scoring points. Sum the exact fractions over all targets.
Also report actual successes for the frozen tie breaks, opportunity counts
and exact expectations under uniform choice among all outside points.
Report both panels and pooled results. A consistent improvement requires
beating both earlier rules and uniform in each panel on the primary
measure. No tuning on these panels, statistical significance or timing claim.
