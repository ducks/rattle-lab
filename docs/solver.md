# Executable sparse repair search

The total Rattle function reads a byte slice of normalized constraints,
computes each feasible weight interval, intersects the intervals, skips
the old value, and selects the first feasible edit. A zero result means
the stream contains no successful completed branch. The application
returns a patch only after independently checking the resulting network
against the observations.

## Try the public case

From the lab root on x86-64 Linux, use the shared compiler package from
docs/toolchain.md or a trusted bootstrapped checkout of the pinned revision.
The model replay needs only the regular proof tools.

```sh
nix develop
make solver-proof
export BOOTSTRAPPED_ROOT="$(nix build ../rewrite-in-rattle#compiler --no-link --print-out-paths)"
make solver-compare
target/solver-build/bazel-bin/solver/solver repair solver/example.json
make solver-suite OLLO=../ollo
```

The first build can take several minutes and needs Bazel dependencies.
The last command additionally needs the pinned Ollo commit available
locally. The build uses a private external module under target/solver-build
and reuses the large Bazel output cache. Use a trusted clean workspace.
The build requires eight separate contract failures. The mutants
return zero from search, read the wrong weight, duplicate a high byte
in place of a low byte, change the old-value marker and shift the
intercept by 7 instead of 8. Three others write zero instead of the
replacement, fail to restore a rejected edit and reverse the two-edit
budget check. Each diagnostic must identify the affected
function and contract. The harness restores the copied source and
requires a successful proof-enabled build before comparisons.

The example yields a patch of [-2, 2, -1, -3, 2], changing index 2.
Supply a JSON file with base (one to three units with integer weights
in [-3,3]), edits (one or two), and rows (1 to 289 triples of x, y and
desired output). Inputs range from -8 to 8 and labels from -462 to 462.
The policy requires at least one change. A fits_observations response
covers only the supplied rows. With conflicting observations the solver
can report no_solution. No target weights or Python interpreter are needed for repair.

Use trusted local files. The reader accepts exactly the three literal keys
above in any order, integer literals and ordinary JSON whitespace. Each key
must appear once. Escaped keys, floats and extra fields are outside this
format. Assertions trap on invalid input without a diagnostic. The driver
reads the whole file before checking the shape. Keep inputs small.

For comparison, python3 -m solver.run solver/example.json independently
constructs the byte stream for the original single-argument interface.
The harness runs the direct command in a temporary directory with an
empty environment and compares its JSON output to repair/inverse.py.

## Data boundary

Rattle tries single edits first. For two edits it visits earlier indices
in ascending order, tries each new value from -3 through 3 except the old
one, and searches every later index before restoring the earlier weight.
This is the branch order in repair/inverse.py.
For each branch it leaves one shifted coordinate k free in 0 through 6.
It translates each normalized ReLU equality to a half-open band
low ≤ a k < end. This step uses the slope and offset before activation,
the sign of the output multiplier and the required residual. It does
not select k or intersect constraints. For zero activation it emits a
one-sided bound. An impossible sign gives the empty band.

Each record is five bytes. The first is the unsigned slope, followed
by two little-endian u16 bounds. Slope values below 64 cover the
supported networks. A record starting with 64 plus the old shifted
weight terminates a branch. Its four remaining bytes are ignored.
Both encoders emit only markers 64 through 70. The total function
handles up to five million bytes, processing complete records only.
The unconfined file driver rejects partial records and oversized files.

Rattle computes the first k reaching each threshold using three comparisons,
with 7 for a missing crossing. It packs the resulting inclusive bounds in
one byte. The loop maintains their maximum lower bound and minimum upper
bound, along with the first answer and a decreasing record count. On a
marker it skips the old weight, tests feasibility and resets the bounds.
A hit is 8 times the zero-based marker position plus k plus one. This
keeps zero distinct from every successful result. Python maps that position
back to the branch and returns the signed weights. The direct driver
submits one branch at a time, up to 1,450 bytes per call. It decodes k,
applies the change and recomputes every label before reporting a patch.

The direct encoder shifts weights by 3, inputs by 8, preactivations by
128 and outputs by 462. Each hidden activation is at most 51, so three
units and the output bias contribute at most 3 × 3 × 51 + 3 in magnitude.
For a free hidden coefficient, subtract its shifted contribution from
the affine preactivation to get the intercept at k = 0. Factor the sign
of the output multiplier into the residual and its magnitude into the
slope and intercept. The remaining equality is t = max(0, b ± a k − c).
For a free output multiplier or bias, shift the offset down by three times
the activation or by three respectively and use a rising linear constraint.

## Checked claims

- Rattle checked the total functions cut, span, token and run against
  solver/specs/Lib.antt. The run contract relates every bounded input
  slice to a prefix fold. Its invariant and measure live in solver/proofs.
- The total functions lower_band and upper_band implement lowerBand and
  upperBand for bounded coefficients and residuals. The AnTT bandLaw uses
  those same definitions. The total sub helper implements natural subtraction.
- solver/model.py combines that exact specification, repair/Complete.antt
  and the Bridge.antt, Normalize.antt, Encoder.antt and Search.antt lemmas in a
  fresh AnTT project.
  AnTT and antt-core with native nat check the connection to the earlier
  model. For correctly encoded rows whose shifted subtractions do not
  clip, encodingLaw proves membership equivalence. Starting with a fresh
  intersection, wireMiss proves reset after rejection and wireHit proves
  the final answer for a feasible branch even with an arbitrary suffix.
  Search.antt connects those results to the outer loops below.
- The binary was exercised on 240 seed-410 networks. Python supplied the
  first three labels and then the first grid discrepancy after each miss.
  Both interfaces matched all 344 Python patches. Each final
  network matched the oracle at all 289 points. Three impossible problems
  returned no solution. The raw empty stream returned zero. The direct
  driver rejected 15 malformed requests and matched the oracle on a
  289-row impossible request with 13 weights. All eight mutants failed
  their respective return contracts. Filtered command output and
  identities are in solver/model.log and solver/binary.log.

## Per-coordinate normalization

For any legal shifted replacement k, membership in the decoded interval
equals the test that substituting k gives the requested output. The
theorems in solver/Normalize.antt factor the surrounding network into
a background output e and a single affected unit.

| Checked model | Claim |
| --- | --- |
| productIdentity, reluIdentity | The shifted affine expression followed by ReLU equals the positive and negative parts of the signed input products and bias. |
| driveBounds, background | Preactivation lies in 77..179. With up to two other units, e lies in 153..771. Pad missing units with zero activation. |
| activationLaw, incomingLaw | For j = 0, 1, 2 (x weight, y weight, bias), substitution gives exactly the interval test for any e ≥ 153 and any label. Both signs and zero slope are included. |
| linearLaw | Free output multiplier with activation h needs 3h ≤ e, implied by the bounds above. |
| biasLaw | For up to three units, editing the output bias gives the same answer as starting the accumulation with that replacement. |

The total Rattle functions preact, intercept, distance and weighted implement
the very definitions used by these proofs. In zeroSlope the original
weights are [0,0,1,1,0]. At (0,0) replacing the first weight by -3
preserves output 1. Subtracting one extra copy of the shifted old weight
would instead silence the unit. The executable mutation changes only
that arithmetic, leaving the specification intact.

## From slices to a branch result

The Rattle contract for attempt relates its return to unpackCode applied
to run on stream. All three definitions in solver/specs/Lib.antt are
also inputs to the AnTT replay. The weight slice contains 5, 9 or 13
shifted weights. Each complete observation occupies three entries in the
row slice. The input reader bounds these to 289 triples.

1. validate checks the shifted weights. drive reads three consecutive
   coefficients. The invariant of fixed relates its accumulator after n
   units to offset, omitting the unit that contains the free coordinate.
2. normalize appends exactly writeRow for the selected coordinate and
   observation. For an impossible sign the encoder keeps the slope and
   writes two zero bounds. This empty interval matches the Python encoder.
3. The branch loop invariant equates the actual buffer after n triples
   with records for that prefix. record appends the slope, both bounds
   in little-endian order, or the marker with four zero bytes.
4. In solver/Encoder.antt, selectLaw connects these reads to incoming
   and linearRow. selectedHit relates each row test to direct substitution
   with the unaffected terms collected in the background. credit accounts
   for signed contributions, including the 153 reserved for an omitted
   unit. selectedFits proves the slope bound and safe subtraction.
5. emitRead and prefixWire establish that the decoder sees every record
   at its intended index. streamMarker covers the final marker and length.
   branchLaw then derives the search code without assuming a correct byte
   stream. decodedBranch, hasReplacement and noReplacement establish
   that a returned 0..6 is a legal changed weight fitting all observations,
   and that 7 means no legal value fits this branch.

## Ordered search and patch application

The executable search accepts a mutable shifted weight slice, observations
and a Boolean authorizing a second edit. Its return contracts check the
Boolean against searchOK and the entire resulting slice against repaired.
The firstIndex definition tests indices in ascending order and returns
the exclusive limit if none qualify. The loop invariants keep the cursor
at or before the first qualifying index and the base unchanged on each
unsuccessful iteration.

Single edits take priority. For pairs, q = 7i + v represents the earlier
index i and its shifted replacement v. trial skips unchanged values,
temporarily writes v and searches strictly later indices. A failed trial
restores the original value before the next iteration. The final index
cannot begin a pair. Each permitted pair therefore has one position in
the scan, including pairs of parameters in the same hidden unit.

Search.antt checks the following claims for legal shifted inputs.

- singleCovers and pairCovers show that any fitting permitted candidate
  implies success. Together they exclude a false miss.
- singleWrite and pairWrite identify the exact list updates and distinct
  indices. The definition of feasible requires the free value to change.
  unchanged shows that a miss returns the original list.
- balance accounts for the skipped unit through every prefix of the
  network evaluation. writtenOutput equates evaluation of the actual
  updated list with direct substitution. searchFits then gives equality
  on every supplied row. Unobserved inputs may still differ.

## Scaling experiment

Run make solver-scale with BOOTSTRAPPED_ROOT configured. The Make target
builds and checks the solver, then writes target/solver-scale.json.
The recorded solver/scale.json includes raw nanoseconds, seed, binary
digest and analytical work counts. scripts/test_scale.py independently
enumerates the candidate sets and checks the first row is impossible.

All weights start at zero. Even two edits give output magnitude at most
72 on the grid. The required output is 462 everywhere, forcing a full
search. Each branch intersects all supplied constraints. With N weights,
the two-edit budget permits 6N + 36 × N(N−1)/2 distinct candidate patches.
The solver processes N + 6 × N(N−1)/2 branches because it solves the final
weight symbolically. These are calculated counts, not instrumented timings.

Median milliseconds for seven launches per case in shuffled order follow.

| Weights | Budget | Branches | 1 row | 17 rows | 289 rows |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 1 | 5 | 0.323 | 0.317 | 0.381 |
| 5 | 2 | 65 | 0.331 | 0.341 | 0.901 |
| 9 | 1 | 9 | 0.325 | 0.316 | 0.436 |
| 9 | 2 | 225 | 0.328 | 0.464 | 2.581 |
| 13 | 1 | 13 | 0.306 | 0.321 | 0.518 |
| 13 | 2 | 481 | 0.372 | 0.679 | 5.521 |

Times include process launch, input reading and output capture. Startup
cost can obscure small differences. A separate GNU time probe reported
384 KiB peak RSS in every configuration. That measurement cannot resolve
smaller changes in memory use. The proof covers all supported shapes
together. One fresh run of repair.proof.check on solver.model.source()
with an empty header took 12.871 seconds including core replay. Timing
a repair excludes building the solver and checking its general proof.

These measurements cover full misses on this host. They do not predict
successful repair latency or behavior beyond 13 weights. A fourth unit
would exceed the current output shift and requires new arithmetic bounds.

## Remaining trust boundary

The encoder and outer search have partial correctness contracts. An assertion
can trap and allocation can fail. Only functions marked total carry
termination guarantees. JSON parsing, copying the request to the search buffer,
printing the patch, file I/O, Python encoder, feedback harness and compilation
are outside the proof. Python's comparison oracle independently checks
the patches against the signed network evaluator. The research compiler,
native arithmetic, operating system and build tools remain trusted.
No production guarantee is implied.

## Overlap with Ollo and next experiments

Review of https://github.com/ducks/ollo at f151e020f3c19ea5b45ca294a199ef3eccb1d3af
on feature/e06-bounded-verification. These are observations from the
source and recorded reports. The lab still replays the earlier pin in
repair/run.py.

- tests/repair_lab.py is unchanged since the fixture pin. Both projects
  use the same signed shallow evaluator and 289-point grid. Ollo's
  tests/visible_solver.py supports mixed-radix candidate ranks and
  reordering. Its canonical two-edit enumeration fixes both indices
  before choosing values. This lab fixes the earlier value before the
  second index. First matches can differ on underdetermined requests.
- docs/research/results/e06.md reports two kernel replays for a mathematical
  interval predicate and a specific shallow pair. E06 uses the same Rattle
  revision. The predicate in tests/wsp.py classifies an input against
  bounds using a multiplier of 9. The lab searches a replacement weight
  in [-3,3]. The E06 rule cannot directly serve as a repair fixture.
  Its two failed Alethe replays remain solver-only evidence.
- Next compare solver cost and label fit on identical visible
  rows, isolating candidate order and recording held-out scores separately.
  Finally use E06's shallow pair as a preservation control. Keep the deep
  witness (4,-3), where two individually preserving edits jointly change
  0 to 1, as a negative control for any future composition claim.
  The current shallow solver cannot execute the deep topology.
