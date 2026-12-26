# How many tests can one question save?

Retain the [switch study](switch-forecast-protocol.md) setup. Use seeds
2026122606 and 2026122607 to draw two panels of 24 distinct nonconstant
17×17 behaviors absent from the plateau, pair, group and switch cohorts.
Pass indices 200 through 247 to group_predict.predict. Use its tie shuffle
for all methods. Freeze predictions, including ties, before discovery.

Each method must ask one of the 240 outside questions. Given the minimum
k for the old 7×7 square, remove rivals caught at the new point and find
the minimum m old questions resolving the rest. The signed saving is
k − 1 − m. A wasted question can cost one extra test. All 49 old answers
and the purchased answer must be determined. Other outside answers are
out of scope. Use the same fixed ternary family throughout.

The group rule already maximizes the saving on all 450 local neighbors.
To try to distinguish its many ties, the new rule maximizes mean signed
savings over 16 independently drawn subsets of 225 of these 450 neighbors.
Use Python Random seeded with 2026122800 plus zero-based target index,
sampling without replacement within each subset. Process the same subsets
for all 240 points. No outcome filtering or tuning.

Primary score is total signed savings, averaged uniformly over each rule's
tied best points before summing across targets. Compare with group, pair,
single, switch, uniform over 240 and keeping the original suite (zero).
A consistent win requires strictly beating every baseline on each panel.
Report both panels and pooled scores, deterministic frozen totals, positive,
neutral and negative selections, and gaps to the best paid point per target.
Also report the best total when skipping is allowed, and the effect of
omitting the single target with greatest available saving (first on ties).

Cross-check positive sets with the old oracle. Replay distinct frozen
selections including losses, plus one maximizing point per target, against
all ternary vectors. Trust the search and minimum solver. No runtime or
statistical significance claim.
