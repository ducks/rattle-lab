# Predicting a shared mistake

Freeze before full discovery. Draw ternary vectors with Python Random
seed 2026122601. Keep the first 24 distinct nonconstant 17×17 behaviors
absent from the three plateau batches. No outcome filtering. Each
target gets one guess among the 240 points outside the centered 7×7
square and inside the centered 17×17 square.

For each target use all 30 one-edit and 420 two-edit neighbors. Represent
each by its set of wrong answers on the large square. Keep distinct
inclusion-minimal nonempty sets, then omit those invisible on the small
square. Count unordered pairs whose two sets are disjoint on the small
square and both contain the guessed point. Maximize this count. Compare
with maximizing individual sets caught using the same pool. Break ties
including all-zero predictions by the same seeded shuffle for each case
(seed 2026122700 plus zero-based index). Report tie widths.

Primary score uses the same definition on the full family's minimal
difference sets from plateau discovery. Divide by the best point's pair
count per target. Average over targets where the best is positive,
report impossible cases separately, and compare with both the individual
rule and the exact uniform mean over points. Report wins, ties, losses
and optimal choices. No tuning or significance claim.

Secondary outcome asks whether the chosen point plus old questions can
resolve the 7×7 square with fewer total questions than its original
minimum. Include the point in the cost. This also resolves the point
itself. Compare both guesses and the exact fraction of all 240 points
that succeed, across all 24 targets. This does not require resolving
the rest of 17×17. Only rivals wrong somewhere on 7×7 matter here.
Use the complete 7×7 conflicts or their reductions after removing rivals
caught by the point. Preserve nonminimal final differences if necessary.
An old-only suite that ignores the new question is outside this metric.

Trust the enumerator and scoring code. Freeze inputs and implementation
of the forecasts by SHA-256. Any later analysis is exploratory.
