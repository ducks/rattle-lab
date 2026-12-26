# Should we pay for the sampled question?

Use the [net savings](net-savings-protocol.md) family, objective and
sampling procedure. The earlier 48 targets are development data.
Keep the exact same selected question whether or not it is purchased.
Declining means retaining the original minimum suite at zero gain.

Primary policy buys only when estimated savings are strictly positive
(sum over 16 subsamples > 0). Compare with always asking, always keeping
the old suite, and buying on a uniformly chosen subset of the same size
in each panel. Also report two sensitivity checks, buying at zero or
better and requiring at least a quarter test in predicted mean savings
(sum >= 4). The latter cutoff was informed by the previous results.
Do not choose the primary policy by looking at the new outcomes.

Draw two fresh panels of 24 ternary networks with Python Random seeds
2026122608 and 2026122609. Exclude constant and duplicate 17×17 behaviors
and all previous plateau, pair, group, switch and net forecast behaviors.
Use the prior neighborhood order and sampler with seeds 2026122900+i
and shuffle seed 2026123100+i, where i runs from 0 through 47.
Freeze both panels and the scoring code before full discovery.

Use total signed savings averaged uniformly over tied top points as
primary. A consistent win requires strictly beating all three controls
on both panels. Pool matched random expectations by summing the panels.
Report purchase counts, frozen outcomes, avoided losses, retained losses
and savings forfeited relative to always asking. Separately measure the
ceiling for perfect foresight limited to accepting or declining the same
point. A random tie is drawn before the perfect decision. Positive gains
count by size. The 49 original inputs must be resolved and the new
question costs one. Missed savings refer to the selected question alone.

Compute every point's gain and cross-check positive sets against the
previous binary oracle. Directly replay all original minima and all
selected suites including declined purchases. No broad significance
claim. Keep subsequent case studies separate.
