# Can the agent choose its own examples?

Use the same 97 ambiguous networks as [the teacher experiment](ambiguity.md).
Each starts with the first three observations from the pinned Ollo suite.
The selector gets the sorted consistent parameter tuples and a public
289-point grid. It gets no case identifier, remaining Ollo examples,
target weights, hidden mismatch location or score. The correct tuple
is among the candidates without any marker identifying it.

For each possible input, partition the remaining candidates by predicted
output. Minimize the size of the largest group. Break ties by the sum
of squared group sizes, then grid order. Under a uniform prior this
second score divided by the pool size is the expected survivor count.
The baseline takes the first point with at least two predictions.

For example, suppose four candidates predict 0, 0, 0, 1 at one point and
0, 1, 2, 3 at another. The latter identifies a unique candidate for
every possible reply. scripts/test_queries.py exercises all four replies.

## Two feedback budgets

- **Single guess** allows at most two adaptive input requests before
  committing once. There is no correctness feedback before that guess.
- **Retry** starts with the lexicographically first guess. If rejected,
  discard it and request one output if multiple candidates remain.
  Repeat once, then commit. Rejection conveys one bit per guess.

Stop early if only one tuple remains. Both policies use the same guess
order. A selector can compute the worst partition without labels. Only
after a point is chosen does the evaluator reveal that output. It also
computes a hindsight score privately by comparing the realized survivor
count with the minimum attainable for the true target over the grid.
A tie for the minimum counts as optimal. This measures one-step quality,
not the shortest possible decision tree.

## Recorded results

| Mode | Policy | Practice solved | Evaluation solved | Evaluation labels | Evaluation guesses |
| --- | --- | ---: | ---: | ---: | ---: |
| Single | First disagreement | 39/47 | 40/50 | 75 | 50 |
| Single | Minimax | 47/47 | 50/50 | 56 | 50 |
| Retry | First disagreement | 39/47 | 44/50 | 48 | 105 |
| Retry | Minimax | 47/47 | 50/50 | 33 | 92 |

In single-guess mode minimax narrowed every actual target to one tuple
before guessing. Of 50 evaluation cases, 44 needed one label and six
needed two. In hindsight 51 of 56 queries tied the best achievable split
for the true answer. In retry mode only 36 evaluation guesses were
made with exactly one candidate remaining. The earlier full-information
teacher solved 50 with 88 guesses. The modes supply different information.

## Alternative targets

Run make query-branches and compare with repair/branches.json. This
separate Python enumeration follows every possible answer branch of
the minimax policy, treating each consistent tuple as a potential target.
Counts are assignments within pools, not globally unique networks.

Across 1,891 evaluation and 953 practice assignments, 338 and 306
respectively remained in multi-tuple groups after two queries. Only four
assignments, all in one evaluation pool, still allowed distinct grid
behaviors. One more query separated those behaviors. Multiple tuples
that agree everywhere on this grid cannot be distinguished by any
number of grid labels. This sensitivity analysis has no AnTT verdict.

## Replay and limits

Inside nix develop, run make queries-smoke for the reordered public
practice fixture. Use make queries OLLO=../ollo for the pinned full run.
Compare the JSON with repair/queries.json excluding checker_seconds.
The original twelve-row control must still yield the exact target.
The evaluator emits one indexed claim per distinct query or guess per
network, sharing repeated terms across policies. The digest covers the
generated AnTT sources in suite order. A false label at the origin must
fail at result0. Every returned label, successful grid agreement and
witness against a rejected guess is audited after simulation using
AnTT and core replay. A checker failure aborts reporting.

The agent and evaluator are separate Python modules in one trusted
process. This is an information-flow convention, not a security sandbox.
See [the model encoding](feedback.md) for trust assumptions. Enumeration,
selection, hindsight scoring and translation into terms remain trusted.
This experiment assumes a correct labeling service and a complete finite
candidate set. It evaluates a deterministic algorithm on reused cases.
It supplies no executable proof or estimate of generalization.

The subsequent tree proof in docs/sufficiency.md checks three-query
recovery directly in AnTT for every enumerated assignment and includes
a checked two-query collision. The Python branch counts above retain
their original evidence scope.
