# When one question catches two mistakes

The previous [minimum-change study](minimum-change.md) found ten cases
where the smallest test suite shrank by one. In every case the old suite
still worked. Why did we have to change the questions?

**Deletion was impossible by construction.** Imagine four old questions
could check the entire larger grid. Then those same four would also
check the smaller grid. That contradicts the premise that five were
necessary there. Even replacing all five with four different questions
from the old grid cannot help. This argument requires the same target,
same rival family and nested domains.

What the count alone cannot tell us is how much of the old work survives.
We studied that separately.

## An example you can check by eye

Fresh case 22 has a 7 × 7 starting grid. Here is one of its shortest
five-question suites and a new question available on the larger grid.
Each column is a network. Bold answers disagree with the target.

| Input | Target 8981112 | Rival 11020611 | Rival 5903274 | Decision |
|---|---:|---:|---:|---|
| (0, 0) | 1 | **0** | 1 | Drop |
| (−3, −3) | 0 | 0 | **−2** | Drop |
| (0, −1) | 2 | 2 | 2 | Keep |
| (1, 2) | 1 | 1 | 1 | Keep |
| (2, −3) | 7 | 7 | 7 | Keep |
| (−4, −5) | 0 | **1** | **−2** | Add |

Nowhere on the original 49 points do both rivals get the same question
wrong. One outside question catches both. The three retained questions
help distinguish other networks. We checked the resulting four against
all 14,348,907 parameter vectors on 17 × 17. The pair illustrates the
mechanism. The entire family determines whether the swap works.

This example uses a different starting suite from the earlier study.
It was the only case where choosing the start with hindsight improved
the number of additions. No weights were trained or repaired.

## How much can hindsight save?

For each row we hold the final size at its minimum. **Fixed** counts
additions relative to the starting suite in the previous experiment.
**Flexible** lets us pick any shortest early suite before counting
additions. **Outside** counts only points beyond the early grid, even
if the final suite needs other new questions within the grid. The three
columns optimize separately and can use different final suites.

| Batch | ID | Early side | Shortest starts | Fixed | Flexible | Outside |
|---|---:|---:|---:|---:|---:|---:|
| Fresh | 2 | 7 | 8 | 3 | 3 | 2 |
| Fresh | 4 | 5 | 20 | 2 | 2 | 1 |
| Fresh | 6 | 7 | 8 | 3 | 3 | 2 |
| Fresh | 10 | 9 | 1,954 | 2 | 2 | 2 |
| Fresh | 18 | 9 | 60 | 2 | 2 | 2 |
| Fresh | 22 | 7 | 919 | 2 | 1 | 1 |
| Fresh | 23 | 5 | 45 | 2 | 2 | 2 |
| Stress | 6 | 7 | 6 | 1 | 1 | 1 |
| Stress | 19 | 9 | 1,786 | 2 | 2 | 2 |
| Stress | 23 | 5 | 18 | 1 | 1 | 1 |
| Total | | | 4,824 | 20 | 19 | 16 |

Every row needs at least one outside question. Six need at least two.
In fresh 2, 4 and 6, optimizing for reuse still costs more than the
outside minimum. For example, fresh 4 can use one outside point with
three inside points, yet no shortest early suite can supply all three
inside points for any such solution.

The earlier comparison went from 34 to 20 new answers by choosing the
final suite carefully. Optimizing the starting suite too only moves 20
to 19. For these ten cases, keeping a record of what we already know
and using it when selecting the final questions made most of the
difference. This is retrospective and conditional on the selected cases.
It does not estimate future test costs, runtime or generalization.

## What was checked

Run `nix develop` and `make boundary`. For the inputs, replay
`make plateau interval minimum-change`. See the [records](../solver/boundary.json)
and [log](../solver/boundary.log).

* [Boundary.antt](../solver/Boundary.antt) extends the definitions in
  [Interval.antt](../solver/Interval.antt). AnTT and antt-core checked
  the old-domain lower bound and a useful second rule. If one old suite
  suffices on the larger domain, any suite resolving the old domain
  does too. Agreement on the old domain implies agreement on that one
  suite. The checker rejected applying the old lower bound to unrestricted
  questions.
* The [pair check](../solver/boundary_pair.py) uses the deep model to
  check the six output triples and disjoint errors on 7 × 7. AnTT rejected
  extending disjointness to 11 × 11. The pair was selected after the search.
* The [search](../solver/boundary.py) uses Rust discovery to obtain
  rival disagreement sets. It enumerates shortest early covers by branching
  on the first selected point of a remaining set. Existing solutions use
  at most two outside points. Where two are used, try every choice of
  all but one question inside and intersect the remaining rivals' outside
  differences. For flexible reuse, try smaller addition counts starting at
  the outside bound by completing retained subsets from the early covers.
  Only one or two additions ever need testing. The Rust endpoint search
  rechecks the selected starting and final suites directly without
  symmetry reduction. [Small controls](../scripts/test_boundary.py) compare
  both search steps with brute force on three points.
* The counts rely on the earlier minimum sizes, model correspondence,
  solver and enumeration. The toolchain pin is in [repair/revision](../repair/revision).
  The generic proofs and model checks leave executable correctness open.
