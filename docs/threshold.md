# Six required tests and a choice of seventh

We reproduced Example 5 from Elena Zamaraeva,
[On teaching sets of k-threshold functions, p. 5](https://arxiv.org/pdf/1502.04340#page=5)
([journal article](https://www.sciencedirect.com/science/article/pii/S0890540116300827)).
This is an independent computation from the published definition.
The paper supplies the example and the two solutions.

## Try the puzzle

Draw two straight lines on a 4 by 4 grid. For each line pick a side,
including the boundary. A dot gets 1 if it lies on both chosen sides
and 0 otherwise. These are the rules for all contestants. You have a
picture in mind and want to show someone enough labels to force them
to draw the same pattern. The lines themselves can differ.

Here is the target. Bold entries are indispensable. The two italic
entries are the candidates for the seventh test.

| y ↓ / x → | 0 | 1 | 2 | 3 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | **0** | *1* | *1* | **0** |
| 2 | 0 | **1** | **1** | 0 |
| 1 | 0 | **0** | **0** | 0 |
| 0 | 0 | 0 | 0 | 0 |

For each bold entry there exists a legal pattern that changes only
that entry. Even seeing the other 15 answers would leave you unsure.
That proves every teaching set needs all six.

Now erase the two italic ones by changing them to zeros. The result
is also legal and agrees on all six bold entries. This is the paper's
counterexample. Any teaching set must include at least one italic entry
to distinguish these two pictures. Either choice actually works against
*every* rival. That last step requires a separate check.

## What we found

| After revealing | Label | Patterns still possible, including the target |
| --- | ---: | ---: |
| Nothing | | 1,620 |
| (0, 3) | 0 | 1,116 |
| (1, 1) | 0 | 428 |
| (1, 2) | 1 | 147 |
| (2, 1) | 0 | 86 |
| (2, 2) | 1 | 43 |
| (3, 3) | 0 | 13 |
| Either (1, 3) or (2, 3) | 1 | 1 |

The order above illustrates the calculation. The target is known to
the teacher. An online learner would have to select inputs without
seeing the full target first.

The paper exhibits two minimal sets. Our enumeration found exactly
two. All 12 remaining rivals after six tests give zero at both italic
positions. The intermediate counts are lab measurements. The minimum
for this particular target is seven. The teaching dimension concerns
the worst target in the class.

## How we covered real coefficients

One half-plane has the form ax + by ≤ c. We examined all 65,536
possible binary patterns. For a proposed pattern with both labels,
a threshold c exists exactly when every positive point (x,y) has a
strictly lower score than every negative point (u,v). The finite set
lets us choose c as the largest positive score. Constant patterns
need no comparisons.

Rescaling by a positive factor lets us take a in {−1, 0, 1}. Each pair
then requires b(y−v) < a(u−x). Equal y coordinates give a direct check.
Otherwise this is an open lower or upper bound on b. We intersect the
bounds with exact rational arithmetic. Equal endpoints fail. This
derivation explains why the [Python enumerator](../solver/threshold.py)
covers the paper's definition without assuming an integer weight cap.

A second search constructs concrete inequalities using integer a and b
from −6 through 6. It tries a threshold below the smallest score and
each distinct score. Both methods yielded the same 174 masks. Intersecting
pairs, including repeated masks, yielded 1,620 distinct behaviors.

For each rival we marked the set of points where it agrees with the
target and all subsets of that set as insufficient. Across all 65,536
possible suites, we kept sufficient ones that fail after any deletion.
Separately we looked for single-point rivals. The intersection of the
minimal suites matched those six points. The lab's existing
[cover solver](../solver/questions.py) also fails at budget six and
finds one of the two published answers at seven.

## Replay and trust

From the repository root in the pinned Nix shell, run

```sh
python3 -B -m unittest scripts.test_threshold
make threshold
```

The [fixture](../solver/threshold.json) records positive coordinates
and witness triples [a,b,c] for the target, the survivors and each
single-point rival. Bit 4x+y encodes point (x,y). The [run log](../solver/threshold.log)
records the AnTT source digest and control result.

AnTT and core check a closed statement over all 174 × 174 ordered
pairs of supplied half-plane masks. For any pair matching the six
labels, either both optional positions are zero or the entire grid
equals the target. They also check realizations of the target, the
published counterexample and six single-position changes. AnTT
rejects removing the exception for two zeros with a type mismatch
at result0. See the [pinned revision](../repair/revision).

The geometric reduction is a hand argument. Enumeration, mask encoding,
fixture counts and statement generation remain trusted Python work.
The checks use AnTT's native natural numbers. This reproduction exercises
the lab's reasoning about test selection. It gives no proof about a
compiled Rattle program or the larger ReLU class in [our pilot](mandatory.md).
