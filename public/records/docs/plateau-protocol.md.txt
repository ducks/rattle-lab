# Forecast protocol before the exact sweep

Predict the first side whose minimum test count stays unchanged through
the last sampled side. Work offline with known target weights and exact
outputs. A change at the final step assigns the last side by convention.
It supplies no evidence of persistence beyond it.

Use 24 fresh 15-parameter networks. Take independent uniform draws
from {-1,0,1} with Python random.Random(2026122505). Keep all draws in
order including constants and repeated behaviors. Use the same weight
box for every rival. Grow centered integer squares with odd sides
3,5,7,9,11,13,15,17. No training or threshold tuning.

Before searching the full class, compute minimum hitting sets using
only legal rivals differing in one or two parameter slots. Ignore
behaviors identical on the current domain. Predict onset from the last
change in this local minimum. Save predictions and input hashes before
full evaluation. Compare a one-slot predictor and always forecasting
the first side. Also compare an online baseline that stops after the
first adjacent pair of equal exact counts and estimates onset at the
first of that pair. If none repeat, use the last side. This baseline
spends actual full searches. Report that cost.

Primary outcome is exact onset matches out of 24. Also report premature,
late, mean absolute error in sampled steps and the case traces. Report
any unresolved cases explicitly. No forecast authorizes skipping proof.
Retrospectively apply the same rule with parameters in [-3,3] to the
fixed block at sides 3 through 10 and the fixed centered diagonal at
6,8,10. Keep those two development examples out of the fresh scores.
