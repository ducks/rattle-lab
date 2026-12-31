# Can we repair a neural network without breaking what already works?

Rattle Labs research note · 30 December 2026

We gave a small network 25 questions. It got 15 wrong. Adding one to every answer fixed all 15. It also spoiled the other ten.

Two inputs explain what happened. At x = 0 the network returned zero and we wanted one. At x = −2 it returned zero and we wanted zero. Once those inputs had produced the same output, no adjustment to that output alone could tell them apart.

## Move the change upstream

The network returned the larger of zero and x. We wanted the larger of zero and x + 1. Adding one before the network clipped negative values to zero made the distinction we needed. The input −2 became −1 and still produced zero. The input 0 became 1 and passed through.

We tested every pair of integers from −2 to 2. The second coordinate had no effect in this example, so those 25 points represented five distinct values of x. The hidden bias change passed all 25. We then checked the 24 points on the outer edge of a larger grid, with coordinates reaching −3 and 3. The same change passed all 24. Adding one at the output passed 13.

That was the fourth of six controlled searches. In the fifth we allowed only the output bias to change. Each of its six possible replacements failed on at least one input. Stopping after the first failure left the answer unknown. Trying all six ruled out a repair under that restriction. Allowing the hidden bias to change again brought back the solution.

## When one edit works

The first two searches used an Ollo practice network with a damaged hidden bias. Its cost depended on the gap between two inputs. On a grid of 289 pairs, 136 costs needed correction and 153 already agreed with the reference.

Changing the hidden bias from −3 to −1 fixed all 136 and preserved the other 153. We widened the search to all five parameters. Of 30 possible single changes, only that same bias adjustment worked. None of the 18 weight changes did.

## When two edits have to work together

In the third search a network with two hidden layers was supposed to return the absolute value of x. It already handled negative inputs. Restoring the first unit’s input weight fixed zero of the ten errors. Its path to the output still had a weight of zero. Setting both weights to one restored the missing positive half. That was the only successful patch among 48 candidates.

For the sixth search we doubled the desired response from the opening example. We tried 30 single changes and 360 pairs. Two pairs worked. One raised the input weight from one to two and the hidden bias from zero to two. The other raised the hidden bias from zero to one and the output weight from one to two. The second patch moved the parameters by two units in total, against three for the first.

## What we checked

We specified the expected repairs in advance. These six cases test whether the search can recover known answers and reject misleading ones. They tell us little about how often a new network will admit a small repair.

Each parameter was an integer from −3 to 3. We required exact answers on the selection grid and ranked successful patches by the number of changed parameters, then total absolute change, then the signed parameter vector in lexicographic order. A second enumeration filled every editable position and filtered by the edit budget. It agreed with the search across 492 candidate evaluations. Some candidates appear in more than one search.

AnTT checked 653 individual output equalities for the five selected repairs and six counterexamples for the restricted search. The core checker replayed those terms. Each deliberately reversed equality failed. The search coverage and ranking depend on the Python replay. The outer ring was tested separately.

Only the first case went through the linked Rattle patch program. With contract checking enabled, its binary matched all 289 source observations. This comparison still depends on the compiler, the printing harness and the reference implementation.
