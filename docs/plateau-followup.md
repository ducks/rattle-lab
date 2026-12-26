# Follow-up after inspecting the first 24 cases

Keep the same experiment and algorithm for producing minimum suites.
Change the seed to 2026122506 for 24 fresh targets. At the first repeat
of two consecutive exact counts k, take only the recorded lower-bound
rivals for the earlier grid. Evaluate those fixed rivals across 17×17.
Use the exact minimum hitting cost over their enlarged disagreement
sets. Retain the plateau signal if that cost is still k. Otherwise abstain.
Also abstain if there is no repeat. Do not retry after abstention.

This is a selective forecast, with equal counts alone as the comparison.
Measure accepted forecasts, premature forecasts among them, abstentions,
and which correct and incorrect signals the filter removes. Report the
number of exact prefix grids inspected. A stable lower bound rules out
a smaller count across the horizon. A larger count remains possible.
This is a simulated sequential decision evaluated on complete traces.
Its inputs exclude all future full searches. The rule was chosen on the
first sample where it retained 12 of 14 correct signals and zero of ten
premature ones. Keep the new batch separate, even for duplicate functions.
