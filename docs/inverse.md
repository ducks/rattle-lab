# Synthesizing a repair from behavior

Can we synthesize a repair without listing all possible networks? Yes
for these sparse integer edits. The general experiment needs a behavioral
oracle. With a known hidden-bias fault, a separate proof gives a one-label
strategy for the whole family.

## One query with a known fault location

Use the public Ollo practice network, holding every weight fixed except
the hidden bias b in [-3,3]. Its output is 2 − 3 max(0, 2(y−x)+b).
Search the grid for a point where even the smallest bias activates the
unit. The first such point is (-8,-6). There the output is −10 − 3b.
One response determines the bias by integer division.

The public behavioral specification requires output 2 when y ≤ x and
5 − 6(y−x) otherwise. At the selected input this gives −7, so b is −1.
The damaged bias was −3. No target array is an input to this derivation.

In repair/Bias.antt the inputs are shifted by 8, output by 462 and bias
by 3. The recover and policy proofs quantify over every allowed shifted
bias. The realizes proof checks the synthesized function against the
piecewise contract. The legal proof ensures a genuine in-range change.
Natural subtraction is truncated, with the signed interpretation limited
to the stated grid. The selection rule and formula are specific to this
fault family. They do not locate an unknown fault.

## Unknown locations and up to two edits

The selector in repair/inverse.py receives only the damaged tuple, edit
budget and labeled points. It tries single coordinates first. For two
edits it fixes a lower-index coordinate and a replacement, leaving the
higher index free. Subtract all other units from the required output.
An output bias or multiplier gives a linear equality. An input coefficient
or hidden bias gives an affine expression inside ReLU. Positive activation
requires exact division and equality. Zero activation permits a half-line.
Zero slopes, zero multipliers and negative signs matter.

Intersect each observation's integer interval with [-3,3], excluding the
old value. Return the first feasible branch and its lowest legal value.
Each support appears in increasing index order. For n weights and budget
two there are n + 6 C(n,2) branches per pass, versus 6n + 36 C(n,2)
possible edits. The branch search remains quadratic. It can revisit
branches after feedback. The solver never builds a pool of full candidates.

Start with three original observations. The evaluator compares the guess
with all 289 points and adds the first mismatch. Each failure adds a
previously unseen point. The evaluator knows the target, while the solver
does not. This counterexample channel is more informative than asking
for a label at an independently selected point. Results are not directly
comparable with the two-query trees in docs/depth.md.

## What the proof checks

For each trace, Python specializes an AnTT program to the selected
coordinates, fixed first edits and observation locations. Within each
branch, AnTT independently uses binary search over the free coordinate.
It orients each monotone row by its endpoint values, takes the largest
lower bound and skips the old value. It checks that choice against the
Python result, the concrete edit budget, and every observed value.
Each failed guess has a checked mismatch. The generated program follows
those tests, and its result must agree with the goal on the full grid.

This is a checked program per target. The Python branch search, absence
of better solutions, completeness of the interval solver, selection of
witness locations and the translation to AnTT have no general proof.
Python enforces tuple shape and parameter ranges. See docs/feedback.md
for arithmetic bounds and trusted components. There is no verified
compilation claim. Ollo's upstream generator enumerates alternatives to
select unique benchmark tasks. That preparation is outside synthesis.
The public examples need no Ollo checkout or candidate enumeration.

## Recorded replay

| Split | Solved | First guess | Total guesses | Branch visits | Row constraints |
| --- | ---: | ---: | ---: | ---: | ---: |
| Practice | 120 | 86 | 164 | 8,471 | 13,301 |
| Evaluation | 120 | 77 | 180 | 11,249 | 18,552 |

Across 240 networks there were 344 guesses and 104 counterexamples.
One task needed five counterexamples. The aggregate legal space was
191,520 edits, counted by formula. The solver visited 19,720 branches.
These counts measure different operations and imply no timing speedup.
The recorded run spent 0.418 seconds on synthesis plus Python oracle
checks and 212.762 seconds on AnTT and core replay. These exclude
fixture generation, source emission and the public negative control.

From the lab root in nix develop, run make inverse-smoke for the
public family and reordered practice trace, then make inverse OLLO=../ollo
with the pinned Ollo commit available. Both require rejection of premature
success. The family control also rejects the original damaged bias.
Tests compare the generated public proofs byte for byte with
repair/Bias.antt and repair/InversePublic.antt. Compare the full report
against repair/inverse.json excluding times. Its digest covers all 240
generated programs in suite order. Private terms are checked in temporary
projects with antt check src and antt-core --allow-native-ext nat.

The follow-up in docs/completeness.md proves the normalized search
and refinement algorithm for arbitrary finite observation sets. It
also tests the correspondence with the Python interval implementation.
