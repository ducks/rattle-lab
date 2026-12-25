# How many questions identify the repaired behavior?

On seed 418, trial zero, the solver recovered the same repair with ten
calls to the reference starting from no observations. Nine carefully
selected answers suffice if we already know the target. The gap comes
from the opening questions on this particular run.

| Selection rule | Answers | Information available |
| --- | ---: | --- |
| Original architecture pilot | 24 | Started with 17 random answers |
| Original policy from scratch | 16 | Previous answers only |
| Plan confirmations from a provisional repair | 10 | Previous answers only |
| [Minimum within original trace](exhaustion.md#how-many-answers-matter) | 10 | Original 24 answers |
| Minimum across the grid | 9 | Full target known |

The two ten-answer sets differ. This is a development case used while
designing the policy. No average-case improvement or optimal decision
tree follows from it. Planning also spends more computation per query.

## What changed

The online solver uses the original minimax rule to split the possible
zero-or-one-edit behaviors. Two answers identify one provisional behavior.
That alone leaves open the possibility that the reference needs more
than one edit. So the solver simulates competing networks using the
**proposal's own predictions**. It finds a small set of places to ask
the real reference to confirm those predictions. Every call is recorded.
A mismatch stops the experiment without accepting the proposal.

The first two calls were (−2, −8) and (−8, −2). The offline solution
replaces both with a single observation at (−8, −8). Both sets share
eight more inputs. The solver had no access to the recorded trace while
choosing its ten questions. The offline optimizer used the target grid
and started with rivals from the earlier trace minimization.

## Checking both directions

The domain and trust assumptions are those of [architecture exhaustion](exhaustion.md).
The goal is agreement on all 289 inputs for every bounded network fitting
the selected answers. Many weight assignments can give identical outputs.

**Sufficiency.** The existing AnTT model checks agreement within the edit
budget. The Rust checker verified with Verus independently accepts both
sets across the full architecture. A separate replay with the previously
built Rattle executable returns the same edit for each, changing the
first coefficient from 0 to −1. The compiler and orchestration remain trusted.

**Necessity.** A rival's disagreement set contains every input where
that legal network differs from the repair. A sufficient question set must
intersect every such set. The Python planner repeatedly picks a smallest
cover and adds a rival when the fast search finds one.

A separate Python check recomputes the differences for 26 global rivals.
It chooses disjoint disagreement sets, tries every choice of one input
per set, then tries all remaining coverage patterns within the budget.
Inputs eliminating identical remaining rivals are interchangeable.
No eight inputs eliminate all 26 rivals. With the online opening fixed,
21 rivals suffice to exclude every completion using fewer than eight
more questions. Both checks reject a deliberately inflated minimum.
These are finite computations relying on Python and the evaluator.
Neither AnTT nor Verus proves the lower-bound algorithm.

## Replay

Use the x86-64 Linux shell and Rust setup in [the checker guide](exhaustion.md).
The first command regenerates the two requests and their rival networks
under `target/questions-{online,global}.json` and
`target/rivals-{online,global}.json`.

```sh
make question-test
# Build the executable if absent, using the separate Rattle toolchain.
make solver-compare
python3 -B -m solver.question_controls
```

[Recorded output](../solver/questions.log) includes both proof replays,
the baseline count, the contradictory-answer control and the binary digest.
The next comparison should freeze the planner and evaluate fresh cases,
including timeouts, refusals and compute time as well as query counts.
