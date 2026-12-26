# What would a paper about unavoidable tests contribute?

First literature pass, 2026-12-25. This is a focused review for the
[paper outline](paper-notes.md). No novelty claim follows from it.

## A puzzle we can defend

In hybrid case 82 the verifier spent its thirteenth query on a question
whose answer every remaining repair already agreed on. Why pay for it?

The answer depends on which possibilities we are trying to rule out.
If we trust the repair budget, the query is redundant at that point.
If we require evidence against the entire bounded architecture, a rival
matches the original everywhere except there. Even the other 288 answers
together would leave that rival alive.

Here is how the information changed in the [saved run](../solver/hybrid.json).
Count each distinct output grid once. The last column counts different
predictions for the later question at (−3, 8).

| Answers already received | Plausible behaviors | Predictions at (−3, 8) |
| --- | ---: | ---: |
| None | 16 | 10 |
| (−8, −8) gives −1 | 7 | 4 |
| Then (−4, 8) gives −1 | 4 | 1 |
| Then (0, 1) gives 5 | 1 | 1 |

So the question could have helped select a repair earlier. Knowing the
damaged slot from the start is a *different* experiment. All six allowed
restorations of slot 7 predict −1 there even before the first answer.

Reproduce the table in the lab shell. This only replays existing data.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
from solver.adaptive import INDEX, behaviors
runs = json.loads(Path("solver/hybrid.json").read_text())["runs"]
case = next(r for r in runs if r["method"] == "hybrid" and r["case"] == 82)
pool = list(behaviors(case["base"]))
for n in range(4):
    print(n, len(pool), len({g[INDEX[-3,8]] for g in pool}))
    x,y,z = case["rows"][n]
    pool = [g for g in pool if g[INDEX[x,y]] == z]
print(case["rows"][12])
PY
```

The table is a retrospective observation. The [mandatory-input evidence](mandatory.md)
is what establishes necessity. The 91 candidate parameter vectors are
correlated alternatives for one damaged network. They give one case
for questions about how frequently this phenomenon occurs.

## Where the ideas already exist

**Exact identification.** A specifying set uniquely determines the behavior
of a particular target within a fixed class. Its minimum cardinality is the
target's *specification number*. The classical *teaching dimension* takes
the maximum over targets. Our nine-answer result is a specification number.
An online policy that starts without knowing the target faces a different
problem. See [Lozin et al., introduction and Definition 8](https://proceedings.mlr.press/v76/lozin17a/lozin17a.pdf)
and [Anthony, chapter 8](https://epubs.siam.org/doi/10.1137/1.9780898718539.ch8).
Anthony explicitly motivates the use of such sets for neural network testing.

**Essential points.** [Zamaraeva, On teaching sets of k-threshold functions](https://arxiv.org/pdf/1502.04340)
is the first paper to read alongside our pilot. It uses the same
single-disagreement criterion on a finite integer grid with Boolean
outputs. It also shows that for some classes essential points alone can
fail to specify the target. Our four essential points and nine required
answers illustrate this distinction for a different class. We should
credit the prior observation and explain how we certify both numbers.

**Removing redundant tests.** [Yao, Zhao and Wang, On Reduct Construction Algorithms, p. 3](https://www2.cs.uregina.ca/~yyao/PAPERS/three_reduct.pdf)
describe indispensable attributes as the core of a table. To translate
this to one target, give each behavior a row and each input a column.
Mark the target as one decision class and every rival as the other.
The columns that distinguish the target from each rival give exactly
our disagreement sets. A column that alone distinguishes a pair belongs
to the core. This translation is ours. Materializing the entire table
would defeat the point of the lab's implicit architecture search.

**Starting with a damaged object.** [Goldsmith et al., Theory Revision with Queries](https://www.cs.uky.edu/~goldsmit/papers/AIJ-to-appear.pdf)
study correcting a formula using queries, with complexity expressed in
terms of revision distance. [Sloan, Szörényi and Turán, Revising Threshold Functions](https://doi.org/10.1016/j.tcs.2007.03.034)
give an efficient revision algorithm combining two query types and
negative results when restricted to either alone. Their [definition of a threshold](https://www.inf.u-szeged.hu/~szorenyi/Cikkek/thresh_func_rev.pdf)
counts selected Boolean variables. Their bounds do not transfer directly
to edits of integer ReLU coefficients. A membership query asks for one
answer. An equivalence oracle can refute a proposed function using the
true target. Our local search finds disagreement between *hypothetical*
networks. Only an actual reference query supplies the missing label.

**What must the tests exclude?** [Chistikov, Checking Tests for Read-Once Functions](https://people.mpi-sws.org/~dch/pub/bl.pdf)
defines a test by its ability to distinguish a given function from every
different function in a specified class. [Vaandrager and Melse, CONCUR 2025](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CONCUR.2025.34)
study how completeness of a test suite depends on the assumed fault
domain for state machines. The connection is methodological. A paper
needs to justify the scope of faults it promises to exclude. Stateful
input sequences and independent grid queries have different costs.

**Constructing a repair.** [Jha et al., Oracle-Guided Component-Based Program Synthesis](https://www.microsoft.com/en-us/research/publication/oracle-guided-component-based-program-synthesis/)
combine oracle examples with solver-based synthesis. [Sotoudeh and Thakur, PLDI 2021](https://thakur.cs.ucdavis.edu/assets/pubs/PLDI2021.pdf)
give point and polytope repair algorithms for supplied specifications.
We ask how many labels suffice when the required behavior is initially
unknown. A guarantee against a supplied property and evidence that a
property captures the original behavior should have separate headings.

**Exact ReLU learning.** [Daniely and Granot](https://arxiv.org/pdf/2105.09673)
give exact reconstruction results using membership queries under
geometric assumptions, with additional conditions for three layers.
Our inputs are restricted to 289 integer pairs. We allow degeneracies
including constant networks. Our certificates cover behavior on those
pairs and say nothing about interpolation between them.

## A precise boundary for the contribution

Let H be all behaviors of the bounded architecture. Let P be the
behaviors within one parameter edit of a damaged copy, including no
edit. For each target f in P and different rival g in H, form the set
of inputs where their outputs differ. A sufficient test set for f must
hit every such set, and hitting them all suffices. A singleton difference
forces its one input. Intersect the forced inputs over f in P to find
what is unavoidable before seeing labels.

This is an elementary consequence of the definitions. Distinguish
three problems when reading other papers.

| Question | What must be supplied? |
| --- | --- |
| Which inputs are individually essential for every plausible target? | For each input claimed, a single-disagreement rival for each target. The rivals can differ. |
| Which one fixed suite would work for every plausible target? | A set hitting every disagreement across all targets and rivals. |
| Which adaptive strategy is cheapest? | A decision rule over possible answers and an explicit cost objective. |

The order of the quantifiers matters. A fixed suite that must work for
every candidate has to include the **union** of their essential points.
The inputs individually required regardless of which target the verifier
encounters are the **intersection**. For example, suppose the allowed
two-bit output grids are 00, 01 and 11, and the plausible originals are
00 and 11. The rival 01 forces the second test for 00 and the first
for 11. No input is individually essential for both, yet a single fixed
suite needs both. This small illustration is independent of Rattle.

Our two cases answer the first question. They do not solve the other two.
The promising contribution is a reproducible method for certifying the
first answer in a bounded integer network, together with measurements
of what that knowledge buys a planner. The existing discovery code uses
case-specific starting points. A general method still needs evaluation.

### A check on the planned experiment

Suppose a policy always finishes successfully for targets in P, asks
one input at a time and caches exact answers. We can move a universally
essential question to the front and then simulate the original policy,
revealing its cached answer only when requested. Each successful path
eventually requests it by necessity. The set of distinct queries is
therefore unchanged on each path. This order argument assumes unlimited
local time and says nothing about paths stopped early by a cap.

That gives us a useful control. Reordering alone can save **zero**
distinct calls under that simulation. To save calls the planner has
to use the early answer to choose a different set. Compare the existing
hybrid, cached reordering and replanning. Keep the same final proof gates.
Record planning failures, caps and elapsed time separately. A certificate
can be valuable even if planning costs more than the calls it saves.

## Search scope and unresolved work

I searched for essential points and specifying sets, checking tests,
theory revision with membership queries, oracle-guided synthesis, exact
ReLU learning, provable repair, and conformance fault domains. I compared
definitions, abstracts and relevant sections of the linked sources.
The Anthony chapter and the Jha paper were screened through their public
summaries. This is a narrative review without exhaustive database coverage.

Next, trace citations to and from Zamaraeva and Sloan et al. Look for
a prior algorithm that takes a restricted target pool and a larger
comparison class and computes the intersection *before* labels. Follow work on object-specific attribute cores and implicit test
minimization. Check whether a close match already emits independently
replayable upper and lower bounds. If so, evaluate it as a baseline and
narrow our contribution to the implementation or comparison.

## Reproduction follow-up

We [reproduced Zamaraeva's Example 5](threshold.md) from its geometric
definition. Six essential points, two seven-point teaching sets and
the published counterexample all matched. The existing lab cover
solver also recovered the minimum on this independent fixture.
