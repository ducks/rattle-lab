# Can a bigger grid be easier to check?

Yes. For one fixed network drawing a diagonal, the smallest sufficient
test suite **fell from 23 tests on 36 inputs to 16 on 100**. For a
network drawing a four-dot block, the minimum reached **27** and stayed
there over a whole family of input domains. We found a single list of
27 points that works across that family.

These are offline test counts. The teacher knows the target, and tests
return exact outputs. A suite suffices when every legal network fitting
those answers matches the target throughout the chosen domain. Finding
the suite and checking it can still be expensive.

## Results

Each entry gives **individually required tests / minimum sufficient
tests**. The first count includes only points every sufficient suite
has to contain. A minimum suite can also need choices among alternatives.

| Side | Four-dot block | Earlier diagonal placement | Centered diagonal |
| ---: | ---: | ---: | ---: |
| 6 | 22 / 23 | 17 / 20 | 14 / 23 |
| 7 | 22 / 25 | 15 / 19 | — |
| 8 | 22 / 27 | 12 / 20 | 9 / 22 |
| 9 | 20 / 27 | — | — |
| 10 | 18 / 27 | — | 8 / 16 |

The first two entries at side six come from the [previous run](grid-comparison.md).
Dashes mean unmeasured. Two real half-planes still need seven labels for
the block and six for the diagonal on every square tested here. We
enumerated pairs of cut masks, checked the six single-point alternatives,
and checked that the block requires either of its two optional points.

The ReLU architecture stays at two hidden layers of width two, with
15 parameters in {−3,…,3}. Rivals can use any of those parameters and
return integer answers. Each target is binary.

* **Block.** Keep the same weights on nested domains. For side n the
  lower left is (−floor((n−2)/2), 2−n). The four positive points have
  x and y both in {0,1}. The top row stays at y = 1.
* **Earlier diagonal.** Use those same domains and draw the diagonal
  from lower left to upper right. The intercept changes with placement.
  We stop at eight because the earlier direct construction would require
  a bias of magnitude four at nine. We make no impossibility claim about
  other constructions.
* **Centered diagonal.** Keep the same weights for x = y and grow both
  axes from [−3,2] to [−4,3] to [−5,4]. Comparing placements at the same
  size isolates the effect of changing the input origin relative to the
  pattern. The sign of that effect differs at six and eight.

### How adding inputs can help

On the small centered grid a rival disagrees only at (−3,−3).
We must test that point. On the next grid that same rival disagrees at
(−4,−4), (−4,−3), (−3,−4) and (−3,−3). The new 22-test suite skips
the old corner entirely. A new test can expose a mistake that previously
had only one way to find it. See the [regression test](../scripts/test_saturation.py)
for the exact witness. Other rivals can also enter contention as the
grid expands, so the effect can go in either direction.

## A plateau we can bound exactly

This follow-up was chosen after seeing the three 27s. Define two
inclusive integer rectangles.

* A = [−3,4] × [−6,1], the 64-point block grid.
* B = [−8,8] × [−8,1], the 170-point rectangle.

**For any input domain D with A ⊆ D ⊆ B, the minimum is 27.** D can
have holes outside A. Keeping the core matters. This conclusion does
not cover arbitrary grids of the same sizes.

1. Take the shortest recorded suite from A. Keep the actual coordinates
   when moving it to B. The independently verified Rust search accepted
   this suite on B. Every rival matching those 27 answers therefore
   agrees everywhere in D.
2. Take 27 of the recorded rivals on A. These are the zero-based entries
   other than 22 and 26 in the side-eight block record. Each disagrees
   with the target at a tested point in A. All 27 remain competitors
   that must be excluded on D.
3. AnTT and core checked that at every point of B **at most one** of
   these rivals disagrees with the target. They also checked a concrete
   disagreement for each rival inside the suite. Even if allowed to
   choose from all 170 points, a single query eliminates at most one of
   those 27 rivals. So 26 queries cannot suffice on D.

The combination is a hand argument. The two endpoints alone would not
prove it. The fixed suite gives an upper bound throughout, and the
disjoint rivals give a lower bound throughout. This leaves 106 optional
points, so the argument covers 2^106 domains without testing each domain.
The number of *individually required* tests can still change.

## Must this eventually happen?

For a fixed target in any **finite** class on nested input domains,
the minimum eventually becomes constant. Here is a short argument.
Consider all points in the union of the domains. For each rival that
differs somewhere, pick one disagreement. Only finitely many rivals
exist, so some finite stage contains every chosen point. After that
stage no new rival can first become distinguishable. A sufficient suite
at any such stage continues to rule out all these rivals forever. The
minimum can now only decrease, and a nonnegative integer can decrease
only finitely often.

This observation assumes a fixed target and fixed rival functions on
the whole union. Finite parameter precision and a fixed parameter count
give that finiteness here. The reasoning supplies no useful onset bound.
We do not know whether 27 persists outside B. We have not established a
plateau for the centered diagonal. No generalization to unbounded real
weights, noisy labels or larger trained models follows.

## Replay and evidence

Use the pinned Nix shell and [Verus prerequisites](exhaustion.md#reproduce).

```sh
make saturation
make saturation-exhaust
make saturation-discover
```

* The first command replays the [records](../solver/saturation.json).
  A separate dynamic program computes the minimum number of inputs needed
  to hit all recorded disagreement sets. It branches on how to exclude
  one remaining rival, caching by surviving rivals. AnTT and core check
  284 target and rival grids, counting repeats, and the separate packing
  argument on B. AnTT rejects a false equality and a duplicated rival.
* The second verifies the specialized Rust source for each domain and
  checks the suites against the full architecture. Each accepted first
  suite meets the witness lower bound. For the squares the intersection
  of accepted suites equals the single-point witnesses. A deletion
  from each first suite must fail. See the [combined run log](../solver/saturation.log).
* The last command reruns the slower discovery from scratch. It uses the
  existing fast Rust counterexample search and compares the resulting
  JSON byte for byte. Indices are column times row count plus row, both
  zero-based before translation. B reuses the side-eight record.

The proof boundary includes the [previous study's assumptions](grid-comparison.md).
Python constructs the domains, validates weights, generates statements,
and performs the combinatorial calculations. The models use AnTT's
native naturals. The Rust checks are at source level. We did not verify
compilation or run a new Rattle executable experiment.
