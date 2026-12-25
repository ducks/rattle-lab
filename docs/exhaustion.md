# A source-verified check for architecture exhaustion

Can another legal network fit the same observations and disagree
elsewhere? A single witness answers yes. Answering no requires covering
every possible network. For architecture decisions with --check, the lab
now runs a second Rust search whose coverage is verified with Verus.

## Reproduce

Use a trusted x86-64 Linux host with rustup on PATH and the lab's Nix
shell. The separate Verus toolchain uses its matching rustup compiler.
Run from the lab root.

```sh
rustup toolchain install 1.100.1 --profile minimal
nix develop
make verus-setup
make exhaustion-test
make structure-test
python3 -m solver.adaptive --guard architecture --check solver/exhaustion-example.json
```

Setup fetches the [Verus Linux release](https://github.com/verus-lang/verus/releases/tag/release/0.2026.12.20.7c69201)
once into target/verus.zip. The release revision is
7c69201dc9760da87be2306d74fc2f281a4fbf50. The helper in
solver/exhaustion.py checks the pinned SHA-256 before each extraction.
The archive includes Z3 and vstd. With the archive and Rust toolchain
cached, the independent replay needs no download. It runs in its own CI
job. The ordinary offline flake check tests the Python integration and
the existing search. Run make exhaustion-test for the actual Verus proof.

The sample has 24 labels and the first weight changes from 0 to −1.
The answer includes the AnTT project digest, Verus version, verified
Rust source digest and input digest. The digests identify the local
replay inputs. To reproduce a verdict, rerun the checks with those inputs.
An answer from the fast search alone has no such certification.

## Exact statement

The model in solver/exhaustion.rs uses mathematical integers. There
are two inputs, two ReLU layers of width two, then a linear output.
Every one of the 15 coefficients, including biases, independently
ranges from −3 through 3. Grid index i means (i / 17 − 8, i % 17 − 8)
using integer division. There are 289 positions.

For a valid grid and nonempty list of observed positions, exhausted
has two verified postconditions.

- A true return implies that **every** legal network fitting the grid at
  all observed positions equals the grid at every position.
- A false return implies the existence of a legal network fitting all
  those positions and differing somewhere on the grid.

The outer checked function also validates the proposal, lengths, positions
and signed labels. It evaluates the proposal at all 289 positions to
validate the supplied grid. A true return establishes that the proposal
fits the labels and every legal network fitting those labels is equivalent
to it. A false outer return can also mean malformed or mismatched data.
The claim allows all 4,747,561,509,943 parameter assignments. It places
no bound on the distance between the reference and the base.

The application still requires the proposed repair to change at most
one weight. AnTT checks the model of that write and agreement among
zero- and one-edit options. Verus checks the wider reference class.
Truthful labels and reference membership in this architecture, or grid
equivalence to some member, are required for transfer to the reference.

## How the Rust proof works

1. In the proof, choose a hypothetical missed counterexample if one
   exists. This ghost value has no effect on the compiled search.
   Loop invariants track the IDs of its first-layer nodes and output
   contributions. Exhausting the outer loop contradicts its existence.
2. Each node has a unique base-seven ID in 0..342. Each second-layer node
   and output gain has one in 0..2400. Both layers use ordered pairs
   with repetition. There is no symmetry or constant folding assumption.
3. A first-layer pair is eliminated only for a label outside its attainable
   magnitude bound or for two equal hidden pairs with unequal labels.
   The proof shows that a fitting network survives both tests.
4. Subtract the first observed value to cancel the bias. Use five weighted
   differences from up to six observations as a signed key. A missing
   position repeats the anchor. The two contribution keys add to the
   required key for any fitting network. Integer bounds are checked.
5. Store all left IDs in 4,093 buckets. For each right ID, scan every
   entry in the bucket of the required complement. The proof tracks
   inclusion across insertions and traversal, including collisions.
6. Derive the bias from the anchor. Check its range, all observations
   and every grid output. Any disagreement that survives the observation
   checks supplies a concrete witness in the proof.

The original optimized program in solver/structure.rs can still guide
queries. Its wrapping projection and traversal have no Verus proof.
An incorrect miss there cannot authorize a checked acceptance. The
second search uses a different key, representation and traversal.
For ambiguous requests the existing AnTT witness check still applies.
Timeout, crash, missing verifier, proof failure and checker disagreement
prevent a checked keep or repair. A failed check is inconclusive.

## Evidence

solver/exhaustion.log records the replay. The machine-readable
solver/exhaustion-manifest.json records the Verus revision separately.
The toolkit's proof-manifest.json schema requires the pinned Rattle
revision for checked entries. Verus verified 43 functions
and proof obligations with --no-cheating and compiled the same source.
All seven deliberately broken sources failed at the expected obligations.
They omit a first-layer node, corrupt a bucket entry, use the wrong
complement, miss a grid point, skip a label check, bypass exhaustion
or reduce the upper bound by one.

Both signed extreme cases passed. Eight corruptions of the weights,
grid, labels and positions failed. The earlier ambiguous corner transcript
was rejected. In the frozen [pilot](structure.md) the checker confirmed
all nine adaptive repairs. For the six pending transcripts the harness
submitted the planted target itself and the checker found ambiguity in
every case. This is a replay on existing data. It does not estimate the
success rate on a new population.

## Trusted boundary

Verus checks Rust source inside the verus! block. Trust remains in the
formalization, Verus, its standard library specifications, Z3, compiler,
runtime and hardware. The text parser in main, Python orchestration,
mapping of weight indices and authenticity of observations are also
trusted. No proof establishes compiler correctness, successful allocation,
runtime bounds, equivalence of the Verus and AnTT semantics or behavior
off the grid. The research compiler and proof tools provide experimental
evidence. No production security guarantee follows.

## How many answers matter?

After the setup above, run these commands from the lab root.

```sh
make minimum-test
python3 -B -m solver.adaptive --guard architecture --check target/minimum-case.json
```

This is a retrospective experiment on trial 0 of seed 418. The repair
changes the first weight from 0 to −1. Assume truthful observations and
the same bounded architecture as above. We ask for the fewest answers
**from this recorded trace** that force the repaired behavior everywhere
on the grid. Different parameters can still implement the same behavior.

- **Sufficiency.** Rows 3, 4, 6, 13, 18, 19, 21, 22, 23 and 24
  (one-based) suffice. The independent Verus-checked Rust search returned
  true on just these ten. The final six in this list were adaptive queries.
  Removing any one of those six even from the full trace permits a rival.
- **Lower bound.** Each legal rival disagrees on some of the 24 rows.
  Any sufficient subset must include a disagreement for every rival.
  The search starts with greedy deletions, then repeatedly finds a smallest
  set covering the known disagreements and asks for another rival.
  A separate Python enumeration re-evaluated 26 rival networks and found
  at least one fitting rival for each of the 1,307,504 nine-row subsets.
  Smaller subsets inherit a rival from any nine-row superset.
  This finite check trusts Python and the evaluator. Verus covers the
  sufficiency checker only.

`target/minimum.json` contains zero-based indices and rival parameters.
`target/minimum-case.json` contains the reduced request. The second command
replays AnTT agreement for permitted repairs and the independent architecture
check. The experiment leaves open whether choosing freely from all 289 inputs
would require fewer answers or how to discover the right ten in advance.

The reduced replay returned `repair` with AnTT project digest
`71e384246817dbc954835b26e14990a22551a9d38c6bfc1a1bfc27a953084878`.
A separate comparison with the existing local Rattle executable returned
the same edit. To repeat that comparison after building the binary with
`make solver-compare`, run the following in the same shell. The negative
control asks the enumeration to support a false minimum of eleven.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
from solver.deep import compare
from solver.minimum import check_lower_bound
from solver.run import BINARY

case = json.loads(Path("target/minimum-case.json").read_text())
patch = compare(BINARY.resolve(), Path("target/minimum-request.json").resolve(),
                case["base"], case["rows"])
assert patch == [-1] + case["base"][1:]
rows = json.loads(Path("solver/exhaustion-example.json").read_text())["rows"]
witnesses = json.loads(Path("target/minimum.json").read_text())["witnesses"]
try:
    check_lower_bound(rows, witnesses, 11)
except ValueError as error:
    assert str(error) == "missing rival for smaller subset"
else:
    raise AssertionError("accepted false lower bound")
PY
```
