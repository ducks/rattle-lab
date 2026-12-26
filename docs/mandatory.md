# The question you have to ask

Imagine testing two calculators. You try 288 inputs and the answers
always match. On the one input you skipped, one calculator says −1 and
the other says −4. No amount of rearranging the first 288 tests can
tell you which calculator you have.

That pair exists in [hybrid case 82](difficulty.md). The input is
**(−3, 8)**. We can pick it out using the damaged copy before asking
the healthy reference a single question.

## What counts as mandatory?

We ask for exact answers at individual points on the 17 by 17 grid.
A set of answers is sufficient for a particular target if every legal
network that fits those answers agrees with the target everywhere on
the grid. Legal rivals have two hidden layers of two ReLUs each and
15 integer parameters in [−3, 3]. We assume the reference belongs to
that class. We want its behavior, which can have many representations.

An input is mandatory precisely when some legal rival differs there
alone. Such a rival survives every test that omits that input. Conversely,
if there is no such rival, asking all 288 other questions suffices.
This argument covers adaptive policies too, since the rival gives the
same answers along the entire path up to that question.

For planning we consider possible originals within one edit of the
damaged copy. **The verification standard still allows rivals at any
edit distance.** If we trusted the edit limit during verification, we
could discard some of the very rivals that force these questions.

## Two ways the answer can go

| Target or planning pool | Evidence for sufficiency | Individually mandatory inputs |
| --- | --- | --- |
| Pilot, first weight restored to −1 | Sets of 9 and 20 | (−8, 3), (−8, 4), (−7, 3), (−6, 2) |
| Pilot, original unknown within one edit | Another original with first weight 2 needs none of those four in its 18 answers | None common to all |
| Case 82, weight 7 restored to 2 | Sets of 10 and 14 | (−3, 8) |
| Case 82, original unknown within one edit | Same upper bound on common inputs, plus 91 single-point rivals paired with their targets | (−3, 8) |

The [pilot](questions.md) gives 45 distinct answers. Nine questions are
the previous minimum. Four are individually required. The other five
can all be avoided together if we accept a longer test. This leaves
open which alternatives fit in nine questions.

Case 82 has 90 possible one-weight changes plus the unchanged copy.
They produce 16 distinct behaviors. We selected the candidate with
the most distinct outputs (21), generated two sufficient sets for it
and found that they share just one input. Any universally required
question must appear in both. For **each** of the 91 parameter vectors
we then found a rival differing exactly there. We reused rivals for
duplicate behaviors and checked each pairing separately.

Here is the surprise. If we know the broken weight was number 7
(counting from zero), all six possible restorations give −1 at (−3, 8).
Asking there tells us nothing about which of the six to choose.
It still rules out a network that would survive every other test.
Picking a repair and certifying it reward different questions.

These are retrospective case studies. Discovery reads only the damaged
weights from case 82. We explored the case before choosing the search
strategy. The 10 and 14 answers are simulated certificates, separate
from the earlier online run. We have no measurement of speedup or
optimality for a new policy. Planning spends local computation and
can be more expensive than querying a cheap reference.

## How to check the result

The [search](../solver/mandatory.py) tries to build another sufficient
set while avoiding the inputs still under consideration. When a rival
disagrees at several blocked points, the search allows one back in and
tries again. Only a single disagreement establishes individual necessity.
When the intersection of sufficient sets equals the witnessed points,
both bounds agree. The pilot starts from the previous nine questions.
Case 82 starts at opposite corners. Fixed starting points guide search
only. A timeout or an unchecked intersection cannot certify a result.

Use the [Linux Verus setup](exhaustion.md#reproduce) and the lab Nix
shell. The last command requires the separate Rattle binary built by
`make solver-compare`.

```sh
python3 -m unittest scripts.test_mandatory
make mandatory-discover
make mandatory
make mandatory-compare
```

* Discovery compares fresh search output with the [certificate](../solver/mandatory.json).
  Point indices are 17(x + 8) + y + 8. The rivals follow the first
  occurrence of each behavior, starting with the unchanged copy, then
  visiting weight indices and replacement values in ascending order.
* Python replays signed arithmetic and checks intersections and coverage.
  AnTT and core check 95 concrete single-point claims over all 289 inputs
  using the [model](../solver/specs/Lib.antt) at Rattle revision
  `3237c1496bb7566637d2bacf51c67d8c984d4e56`. AnTT rejects a shifted point.
* The Verus-checked Rust search independently accepts five sufficient
  sets in table order and rejects the ten-answer set with (−3, 8)
  removed. The [run log](../solver/mandatory.log) includes proof source
  and input digests. The set argument combining the checks is by hand.
* The Rattle deep solver matched Python on 190 requests. For each side
  of every claim we changed weight zero and requested a one-edit repair
  against all 289 labels. Equivalent repairs are allowed. This tests
  the executable. The model checks leave compiler correctness, the
  Python bindings and the [checker trust assumptions](exhaustion.md)
  outside the proof.
