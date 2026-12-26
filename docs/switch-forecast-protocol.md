# Predicting when to use the group rule

Use the group rule if its best estimated reduction in the local test
count is strictly positive. Otherwise use the single-pattern rule,
including on a zero gain. Inherit the selected rule's entire tied set
and its frozen pick. No second guess.

Use the [group study](group-forecast-protocol.md) setup unchanged apart
from the cohort and tie seeds. Draw 24 ternary targets per panel with
Python Random seeds 2026122604 and 2026122605. Keep the first distinct
nonconstant 17×17 behaviors, excluding both new panels' earlier draws
and the plateau, pair and group cohorts. Pass indices 100 through 147 to
group_predict.predict. Freeze both panels before full discovery.

All rules use the same 450 neighbors. Each gets one of 240 outside
points. A success requires fewer questions than the old 7×7 minimum
while resolving every old answer, including the cost of asking the new
question. It need not resolve any other outside point.

Primary measure is the sum of exact per-target success fractions over
each rule's tied best points. Consistent improvement requires strictly
beating group, pair, single and uniform choice on this measure in each
panel. Also report pooled values, actual frozen hits, how often each
branch runs, and whether the switch beats randomly assigning the same
number of group calls within each panel. The latter expectation mixes
the group and single totals in proportion to branch use. Pool it by
adding panel expectations. Report all targets including impossible cases.
No tuning or significance claim. Replay each distinct successful selected
suite against all concrete vectors. Preserve negative results.
