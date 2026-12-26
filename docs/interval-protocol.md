# Interval transfer protocol

Post-hoc analysis of the same 24 follow-up and 24 stress targets as
[the plateau study](plateau.md). The earlier 19 successful transfers
and the count results are already known. No new holdout is claimed.

For each row take the earlier side of the first adjacent tie in minimum
count. Keep rows without a tie separate. Use the stored suite unchanged.

* Upper bound. Search all ternary networks for agreement on those tests
  and a disagreement anywhere on the final square. Stop at the first
  counterexample and validate it independently with Python.
* Lower bound. Use the stored early rival set. Require each rival to
  disagree somewhere early. Compute the cheapest way to distinguish
  those rivals when every final point is available.
* Cross-tabulate both checks against whether every recorded minimum from
  that side onward equals the early count. A failed lower check means the
  selected rivals were insufficient. A failed upper check refutes reuse
  of this suite, even if another suite of equal size works.

Before scoring, check the conditional implication for arbitrary nested
domains and a fixed family of functions. Reject attempts to use only
early sufficiency or only a lower bound restricted to early tests.
Neither the enumeration nor the evidence-to-model mapping is proved.
