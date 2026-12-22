# Three queries suffice for behavioral recovery in the enumerated pools

For every candidate in a pool, supply its output whenever the tree
requests a grid label. The returned network must agree with that candidate
at all 289 inputs. Each pool uses one fixed tree for every possible target.
The theorem allows several sets of weights to implement one behavior.

| Ollo seed 410 split | Ambiguous pools | Checked candidate assignments |
| --- | ---: | ---: |
| Practice | 47 | 953 |
| Evaluation | 50 | 1,891 |

The three original observations are given before the query budget starts.
The 2,844 assignments are counted within their pools. They include the
alternative targets that the earlier single-guess experiment did not use.
All use the same greedy minimax partition rule as repair/selector.py.

## What AnTT checks

The type Tree in repair/Tree.antt nests exactly three Step records. Each
step has a point and a continuation that takes one natural-number answer.
The interpreter recover alone supplies oracle outputs. Coordinates are
reduced modulo 17 to stay in the shifted grid. Early leaves ignore padding
answers. The generated branches compare a single answer with thresholds
in a balanced decision tree. Labels outside the candidate predictions
have no correctness guarantee.

Each candidate f has a closed theorem Agrees (recover tree f) f.
The certificate proves two things by reduction.

1. The actual tree evaluated against f reaches the specified leaf.
2. That leaf and the candidate agree on both nested all_below 17 ranges.

The lemma certify substitutes the recovered function for the leaf in the
agreement proof. Thus a partition table with a misrouted answer can fail
even when a correct leaf is present. Candidate and leaf formulas use the
two integer encodings in repair/proof.py. See docs/feedback.md for their
bounds. A shared leaf is allowed only when its behavior agrees with each
candidate routed there.

## Why two queries can fail

In one evaluation pool of 413 candidates, a pair of possible targets
answers the first two questions identically. AnTT checks both equalities,
the identical recovery from the truncated tree, and disagreement on a
grid point. The runner separately requires a type mismatch at result0
when asked to prove successful recovery for a failing alternative.
This rules out the two-query prefix of this strategy for that pool.
A global lower bound across all possible strategies remains open.

## Reproduction

From the lab root inside nix develop, use a trusted Ollo clone containing
the revision in repair/sufficiency.json for the full run.

```sh
make sufficiency-smoke
make sufficiency OLLO=../ollo
```

The public fixture uses the reordered practice case from docs/ambiguity.md.
The smoke test rejects an incorrect constant answer and checks all 20
assignments. The unit tests compare the generated project byte for byte
with repair/Public.antt. The full run verifies the pinned suite digest,
reconstructs each candidate set and requires the original twelve-row
control, split sizes and expected negative control. Every positive
project goes through antt check src and antt-core --allow-native-ext nat
with a fresh cache. Compare the output with repair/sufficiency.json,
excluding checker_seconds. The proof digest covers the concatenated
three-query projects in suite order. The two-query collision has its own
digest. Generated evaluation terms stay in private temporary directories.

## Trust boundary

This is a finite family of model proofs. The AnTT kernel, native naturals,
toolchain and host remain trusted. Python still enumerates the allowed
edits, applies the visible constraints, selects minimax points, emits
the network definitions and accounts for coverage. The checker evaluates
the emitted strategy directly. It does not prove that Python generated
every legal candidate or chose an optimal tree. Reliable labels and
membership in the specified pool are assumptions. No guarantee extends
to unseen networks, exact parameter identification, or compiled code.

The follow-up in docs/depth.md closes the worst-case question for
these pools with a different strategy. It preserves the original
three-query certificates and the failure of the greedy prefix.
