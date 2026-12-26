# How hard is it to recognize a network that always says 3?

Imagine a machine that returns 3 for every pair of inputs. Another machine
also returns 3, except at (8, 8) where it returns 4. If you never ask
about (8, 8), you cannot tell those machines apart from their answers.

We built the second machine. We also built one for (8, 7) and many other
positions. Each is a legal network in the same 2–2–2–1 integer ReLU
architecture. A single question rules out only one of these particular
rivals. Even an adaptive planner needs to ask about every marked point
on the constant-answer path.

## Lower bounds from the two comparisons

All 12 constant targets in the [hybrid comparison](hybrid.md) and all
five in the [deletion comparison](deletion.md) reached
the 32-question cap. We investigated these retrospectively.

| Constant answer | Cases | Distinct mandatory inputs per case |
| --- | ---: | ---: |
| −3, −2, −1, 1, 2 or 3 | 16 | At least 152 |
| −8 | 1 | At least 96 |

These 152 positions are mandatory for each constant in the first row.
Each # is a different witness network's sole disagreement. Dots denote
positions left open by this construction. The origin is at the center.

```text
#################
#.######.######.#
##.#####.#####.##
###...........###
###...........###
###...........###
###...........###
###...........###
#...............#
###...........###
###...........###
###...........###
###...........###
###...........###
##.#####.#####.##
#.######.######.#
#################
```

The inference uses the full architecture as the class of possible healthy
networks, even though our repair may change at most one parameter. It
requires truthful point queries and agreement on all 289 inputs. It would
be a different question if we trusted the healthy network to be one edit
away. The bounds do not establish sufficiency, a global minimum, or why
the other nonconstant capped cases failed.

## How the rivals work

The [generator](../solver/spikes.py) includes 13 small sets of coefficients
for the first construction. Applying sign changes and swapping input axes
produces 96 distinct positions. One neuron in the second hidden layer
provides the single-point difference. Its neighbor supplies a constant 3.
The output gain and bias set the baseline. For example, with a gain of −3
and bias 1, the baseline is −8.

Seven more sets of coefficients produce 56 additional positions. Write
h and g for the two nonnegative integer outputs of the first layer. Then

```text
ReLU(2 − h − 2g) − ReLU(2 − 2h − 2g)
```

is 1 exactly when h is 1 and g is 0. Both terms vanish for positive g or
h at least 2. At (0, 0) they cancel. This uses both second-layer neurons,
so only the final bias remains to set the baseline. It must be in [−3, 3].

## Evidence

Run `make spikes` in the lab Nix shell. Python verifies distinct positions,
parameter bounds and every output using a separate layer traversal.
AnTT and its core checker with the native natural number extension checked
1,008 concrete model claims across seven output values. Each claim checks a
single disagreement over the entire grid. Moving the claimed disagreement
from (8, 8) to (8, 7) triggered the expected type error. Distinctness,
fixture identification and the counting argument remain outside AnTT.

After building the existing Rattle executable with `make solver-compare`,
run `make spikes-compare`. For each rival, change its first coefficient
and ask the executable to recover the original edit from all 289 rows.
It selected the expected edit in all 1,008 comparisons. These are executable
tests. They do not prove compilation or the complete search pipeline.
The [saved log](../solver/spikes.log) records the digests and outcomes.
