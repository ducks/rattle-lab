# Can we predict a useful question?

**Sometimes.** On 24 new targets, our local pair rule chose a question
that made a shorter suite possible eight times. A simpler rule also
succeeded eight times. Choosing uniformly would average 4.525 successes
on these same targets. Neither rule ever found a question with the
highest pair count.

The most useful result was a failure. In one case **all 23 questions
that saved a test scored zero** on the very measure we tried to maximize.

## What we predicted

The [previous example](boundary.md) found a question that exposed two
rivals whose mistakes never overlapped on the old grid. Could we find
such a question cheaply? We froze a [protocol](pair-forecast-protocol.md)
and [choices](../solver/pair-choices.json) in commit fd058a3 before
running discovery. The predictor saw the target weights and computed
answers from them. It generated only the 450 networks differing in one
or two of the 15 ternary parameters.

For each rival, mark every point where its answer differs from the
target. Collapse identical patterns and keep the smallest by inclusion.
If one pattern contains another, any test catching the smaller one
already catches the larger. For scoring, discard patterns with no
mistake on the old 7×7 square.

The pair rule looks at pairs of patterns with no old mistake in common.
It chooses one of the 240 outside questions that catches the most such
pairs. The single rule counts individual patterns instead. We scored
both choices on the full family after making the predictions.

## Two different scores

| One guess per target | Mean fraction of best pair count | Targets allowing a shorter suite |
|---|---:|---:|
| Local pair rule | 31.0% | 8 |
| Local single rule | 25.9% | 8 |
| Uniform choice, exact expectation | 17.3% | 4.525 |
| Best pair count with full information, retrospective | 100% | 12 |

Every target had at least one pair that could be caught together.
We normalized by the maximum for each target before averaging. Head
to head the pair rule won eight times, tied seven and lost nine to the
single rule. It beat the uniform mean on 13 targets and lost on 11.
Large wins matter here. These rows do not establish a reliable advantage.

For the second score, we can rearrange the old questions and must pay
for the outside question. Together they must determine all 49 old
answers and the new answer. We make no demand on the other 239 points.
A shorter suite existed in 18 cases. Four successes were common to
both predictors and each had four of its own.

**Ties matter.** Every local pair forecast had multiple top choices.
Six had no local qualifying pair at any point, so the frozen tie break
picked among all 240 points. Two of the eight successes came from
those six. In a post-hoc check averaging over every tied choice,
the pair rule would score 35.3% and 8.77 successes, the single rule
26.0% and 9.15. Even with full information, maximizing pair count
missed six of the 18 opportunities regardless of tie break.

## A hit and a miss

**Case 7.** The pair rule picked (8, −6) from 30 tied guesses. It
caught 144 qualifying pairs out of a best possible 252. The old minimum
was seven and a six-question suite worked. After scoring, we selected
one pair of rivals for a model check. Target 9693291 answers 1. Rivals
10789956 and 4301856 answer −3 and 4. AnTT and core checked these values,
the lack of shared errors on the old grid and the double hit. AnTT
rejected a claim that only one was wrong.

**Case 12.** The target was 8454772. The original four questions could
be (0, 0), (−1, 1), (−2, −2) and (2, 1). All 18,424 old triples
failed. With **(4, 0)** available, just **(−3, −3)** and **(3, 3)**
alongside it sufficed. Both frozen predictors missed this opportunity.

That outside point catches 5,587 of 6,042 minimal patterns. Every two
it catches share some old mistake. No single old point catches them
all. This is why the pair score is zero. The location of the shared
mistake changes depending on which pair you pick.

Here is a toy version of the same distinction. Each × is a wrong answer.

| Rival | Old A | Old B | Old C | New |
|---|:---:|:---:|:---:|:---:|
| First | × | × | | × |
| Second | | × | × | × |
| Third | × | | × | × |

Every pair already overlaps. You still need two old questions or one
new one. A next experiment could predict the reduction in the number
of questions needed for the entire local family, then test that rule
on fresh targets. These 24 have already informed the idea.

## Replay and evidence

Run `nix develop`, `make pair-forecast` and `make check`.
The [scores](../solver/pair-scores.json) list counts in point ID order
49 through 288 and the successful outside IDs. Sort the integer square
by maximum absolute coordinate, then x and y. The [log](../solver/pair-forecast.log)
records suite IDs, the AnTT input digest and the rejected control.

* [Discovery](../solver/pair_layers.rs) reuses the plateau enumerator.
  Separate minimal sets for visible and invisible rivals preserve the
  old-domain obligations when computing suite savings. An invisible
  subset can otherwise hide a visible rival. [Scoring](../solver/pair_score.py)
  restores global minimality for the pair metric, then counts qualifying
  pairs using bit sets. For savings, the minimum on a subset of rivals
  is a lower bound. A candidate hitting every remaining rival attains
  that bound. [Tiny controls](../scripts/test_pair_forecast.py) compare
  both computations against direct enumeration.
* [Post-hoc checks](../solver/pair_audit.py) replay successful guesses
  against all 14,348,907 concrete vectors without symmetry reduction.
  The [case 12 audit](../solver/pair_counterexample.py) checks all old
  triples against the stored differences and replays an old four and a
  three-question replacement for each of the 23 successful points.
* The pair proof concerns the [deep model](../solver/specs/Lib.antt)
  at the [pinned revision](../repair/revision). Pair counts, suite minima,
  discovery and executable behavior remain computational evidence.
  No measured speedup, generalization or verified compilation is claimed.
