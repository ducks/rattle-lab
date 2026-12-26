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
The build requires eleven shallow contract failures and two additional failures
for the separate deep command in docs/deep.md. One mutant wraps thresholds
modulo 65,536. Others return zero from search, read the wrong weight, duplicate a high byte
in place of a low byte, change the old-value marker and shift the
intercept by 7 instead of 8. Three others write zero instead of the
replacement, fail to restore a rejected edit and reverse the two-edit
budget check. The cache controls duplicate the x coordinate in place
of y and remove the wrong signed contribution. Each diagnostic must identify the affected
function and contract. The harness restores the copied source and
requires a successful proof-enabled build before comparisons.

The example yields a patch of [-2, 2, -1, -3, 2], changing index 2.
Supply a JSON file with base (one to 250 units with integer weights
in [-3,3]), edits (one or two), and rows (1 to 289 triples of x, y and
desired output). Inputs range from -8 to 8. For U units the label magnitude
limit is max(462, 153U + 3), preserving the original range for U ≤ 3.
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
The Python wrapper batches complete branches at the one-million-record
limit. It resets marker positions in each file and stops at the first hit.
The signed Python reference uses a common shift of 462 for the label and
offset, which cancels in their difference. Python permits negative offsets.
The natural-number proof and the Rattle encoder use the larger shift below.

A residual can exceed 65,535. The encoder computes the band in full
precision, then caps each endpoint at 65,535 before writing it.
For any slope a below 64 and shifted weight k in 0..6, a k ≤ 378.
No legal product can reach either a capped endpoint or the original
larger value. AnTT checks this as thresholdCut for arbitrary natural
thresholds and uses it in wireLaw. Rattle checks the threshold function
against that same definition.

For example, use 250 copies of [3,3,3,-3] and bias -2. At (8,8) the
units contribute -38,250. A label of 27,283 requires a shifted bias
of 65,536. Wrapping the band [65,536, 65,537) would admit k = 0.
Capping makes the band empty. Both interfaces rejected this repair.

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
128 and outputs by 38,253. Each hidden activation is at most 51. With
250 units and an output bias, the maximum magnitude is 250 × 3 × 51 + 3.
The shifted accumulator ranges from 0 to 76,506.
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
  driver rejected 24 malformed requests and matched the oracle on a
  289-row impossible request with 13 weights. All thirteen mutants failed
  their respective proof obligations. Filtered command output and
  identities are in solver/model.log and solver/binary.log.

## Per-coordinate normalization

For any legal shifted replacement k, membership in the decoded interval
equals the test that substituting k gives the requested output. The
theorems in solver/Normalize.antt factor the surrounding network into
a background output e and a single affected unit.

| Checked model | Claim |
| --- | --- |
| productIdentity, reluIdentity | The shifted affine expression followed by ReLU equals the positive and negative parts of the signed input products and bias. |
| driveBounds, credit, ceiling, prefixRange | Preactivation lies in 77..179. Each unit consumes at most 153. Before each addition at least 153 remains, and the accumulator never exceeds 76,506. |
| scaledIntercept, wordsFit | The scaled intercept fits the existing 1,024 bound. Both capped bounds fit the 16-bit record fields. |
| activationLaw, incomingLaw | For j = 0, 1, 2 (x weight, y weight, bias), substitution gives exactly the interval test for any e ≥ 153 and any label. Both signs and zero slope are included. |
| linearLaw | Free output multiplier with activation h needs 3h ≤ e, implied by the bounds above. |
| balance, writtenOutput in Search.antt | Bias edits and hidden-unit edits agree with replaying the updated array for up to 250 units. The earlier background and biasLaw lemmas retain the three-unit example. |

The total Rattle functions preact, intercept, distance and weighted implement
the very definitions used by these proofs. In zeroSlope the original
weights are [0,0,1,1,0]. At (0,0) replacing the first weight by -3
preserves output 1. Subtracting one extra copy of the shifted old weight
would instead silence the unit. The executable mutation changes only
that arithmetic, leaving the specification intact.

## From slices to a branch result

The Rattle contract for attempt relates its return to unpackCode applied
to run on stream. All three definitions in solver/specs/Lib.antt are
also inputs to the AnTT replay. The weight slice contains 4U + 1 shifted weights
for U in 1..250. Each complete observation occupies three entries in the
row slice. The input reader bounds these to 289 triples.

1. validate checks the shifted weights once per suffix. prepare calls
   fixed with the slice length as its index, so every unit contributes.
   Its invariant relates each cache prefix to totals. drive reads the
   three consecutive input coefficients for the selected unit.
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

## Reusing unchanged contributions

A suffix search fixes the weights and tries each remaining coordinate in
order. Its local cache holds one shifted full output per observation,
at most 289 × 4 = 1,156 bytes of values. Every earlier edit starts a
new suffix with a fresh cache. The suffix invariant holds the weights
constant until a successful write returns. Rejected trials restore the
old prefix. No signature or probabilistic cache key is involved.

For a hidden unit with activation a and shifted output multiplier d,
the solver recovers its background as total + 3a − da. For a free output
bias it subtracts the shifted bias instead. In solver/specs/Lib.antt,
cacheLaw specializes balance to setting a weight to its current value.
It proves both identities before subtraction, which rules out a spurious
equality due to clipping at zero. The shared balance and credit lemmas
now compile with the executable specification and replay in the model.

totalsSize and totalsRead connect a cache index to the input triple at
the same position. The explicit branch-normalize-requires proof checks
this lookup at the call site. normalize still promises exactly writeRow,
including the original offset definition. The observable search contract,
record layout and arithmetic bounds are unchanged.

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
- The shared balance lemma accounts for the skipped unit through every prefix of the
  network evaluation. writtenOutput equates evaluation of the actual
  updated list with direct substitution. searchFits then gives equality
  on every supplied row. Unobserved inputs may still differ.

## Wide regression cases

Run target/solver-build/bazel-bin/solver/solver repair solver/wide.json.
This synthetic 101-weight case has 17 supplied labels. The damaged
array differs from the reference on 236 of 289 grid points. The solver
changes index 17 from 2 to -1 and index 95 from 0 to -3. Both the raw
and direct interfaces recover the reference. Python checked all 289
points, including the 272 absent from the request.

The first exploratory pair was 13 and 95. Index 13 belongs to a unit
with zero output multiplier. The solver leaves that weight damaged and
edits only 95, yet matches the reference everywhere on the grid. We
kept this case and selected 17 for a second, observable defect. These
fixtures demonstrate behavior and parameter identity can differ. They
are development cases, not a held-out accuracy estimate.

For a separate boundary control, solver/compare.py sets every unit to
its maximal activation at (8,8). Achieving the extreme signed label
forces all contributions and the bias to be extremal. With the final
multiplier and bias erased, one edit must fail and two edits must
recover the exact pair. We exercise both
signs at 17, 41, 101 and 1,001 weights. Positive 41- and 101-weight requests
also run with all 289 rows in Rattle. The 41-weight raw comparison
crosses the real file limit. At 1,001 weights the raw interface
checks the one-edit misses. The direct executable also checks both
two-edit repairs against the forced solution. Generating millions of
branches with the Python encoder is outside this test.

One exploratory run timed out processing
a malformed request during concurrent builds. The rerun with core dumps
disabled rejected the original 22 bad inputs. A timeout never counts as rejection.

## Historical comparison through 101 weights

Run make solver-scale in the compiler environment for the original 30
full misses. With a trusted baseline executable from 86c726b, run
make solver-scale BASELINE=/absolute/path/to/solver to include both
binaries and two successful repairs. To build the baseline from scratch,
use a separate local checkout of that commit and make solver-compare
with the same BOOTSTRAPPED_ROOT. The executable in that checkout is
target/solver-build/bazel-bin/solver/solver. Keep the two build trees
separate. After building both, the timing step alone is reproducible with

```sh
python3 -B -m solver.scale --baseline /absolute/path/to/solver >target/solver-scale.json
```

The cached build in this comparison came from fe2d212.
solver/scale.json records the two binary digests, seed, raw samples,
peak RSS and work counts. The harness shuffles requests and binary order,
checks every output and records seven wall times per case per binary.
The table shows medians in milliseconds for 289 observations. Speedup
is baseline median divided by cached median. The JSON also covers one
and 17 observations.

| Weights | Budget | Outcome | Baseline ms | Cached ms | Speedup |
| ---: | ---: | --- | ---: | ---: | ---: |
| 5 | 1 | miss | 0.379 | 0.377 | 1.00× |
| 5 | 2 | miss | 0.856 | 0.840 | 1.02× |
| 9 | 1 | miss | 0.415 | 0.412 | 1.01× |
| 9 | 2 | miss | 2.476 | 2.124 | 1.17× |
| 13 | 1 | miss | 0.486 | 0.441 | 1.10× |
| 13 | 2 | miss | 5.532 | 4.167 | 1.33× |
| 41 | 1 | miss | 1.106 | 0.667 | 1.66× |
| 41 | 2 | miss | 93.484 | 40.493 | 2.31× |
| 101 | 1 | miss | 3.994 | 1.155 | 3.46× |
| 101 | 2 | miss | 1124.216 | 250.220 | 4.49× |
| 101 | 2 | first | 0.443 | 0.429 | 1.03× |
| 101 | 2 | last | 1130.074 | 261.750 | 4.32× |

For a miss, the zero base can reach magnitude at most 72 even with two
edits. Every requested label is 462. scripts/test_scale.py independently
enumerates these edits and checks the first row is impossible. The first
hit requests zero everywhere, so the first legal change to an input
weight works. The last hit requires both the final multiplier and bias
to reach 3, forcing the final allowed pair and value at (8,8).

With N weights a full two-edit miss covers 6N + 36 × N(N−1)/2 patches
in N + 6 × N(N−1)/2 branches. With 101 weights that is 182,406 patches
and 30,401 branches. Earlier code recomputed the whole background for
each row of each branch. The cache evaluates the full network once per
row in each of 1 + 6(N−1) suffixes. A branch then reevaluates at most
one unit per row. At fixed row count, full two-edit work therefore grows
quadratically in width under this cost model. These are analytical counts.

Measurements include process startup, reading and output capture. They
exclude compilation and proof replay. Small cases vary around launch
cost. The five-weight two-edit miss with one row took 0.334 ms cached
versus 0.323 ms before. A separate GNU time probe reported 384 KiB peak
RSS for both binaries on every case. This does not resolve small changes
in memory use. The results describe this host and the supported widths.
This paired experiment stopped at 25 units.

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

## Repair with 1,001 weights

Run make solver-thousand with the compiler environment above. It runs
the public controls, a mixed-sign repair and 20 timing cases. After
building the binary, run either experiment separately in the Nix shell.

```sh
python3 -B -m solver.heldout
target/solver-build/bazel-bin/solver/solver repair target/heldout-request.json
python3 -B -m solver.scale --thousand >target/solver-thousand.json
```

solver/heldout.py draws 1,001 integer weights uniformly from -3 through
3 with Python seed 410. It zeros an input coefficient at index 817 and
a multiplier at 995. The solver receives the damaged weights and 17
randomly sampled labels. It restored -1 and -3 at the respective indices.
The signed Python evaluator checked the returned edits and supplied rows.
Of the remaining 272 grid points, 177 differed before repair and zero
afterward. solver/heldout.json records the result. This synthetic fixture
has exact parameter recovery. Other weights can compute identical outputs,
and fitting 17 labels alone gives no general guarantee on unseen inputs.
The harness reports held-out failures separately from contract violations.

### Full search cost

solver/thousand.json records three shuffled timed trials and a separate
GNU time memory probe per case. Every invocation checks the exact response.
The benchmark uses the same impossible, first-hit and last-hit constructions
as the historical comparison. At larger widths the impossible case follows
from the zero base. Two edits can create at most one nonzero product of
a multiplier and an activation, bounded by 3 × 24. Spending either edit
on the output bias leaves every product zero. Thus 462 is unreachable.

At 1,001 weights a two-edit miss represents 18,024,006 distinct patches.
The solver visits 3,004,001 branches and encodes 868,156,289 constraints
for 289 rows. These counts follow from the loop bounds. The solver works
on one branch at a time and never materializes that many patches.

Median wall times on this host for 289 observations, including process
startup and JSON handling, were as follows.

| Weights | One-edit miss | Two-edit miss |
| ---: | ---: | ---: |
| 101 | 1.22 ms | 0.271 s |
| 401 | 3.56 ms | 4.592 s |
| 1,001 | 8.37 ms | 28.649 s |

At 1,001 weights the first hit took 1.50 ms and the last hit took
29.078 s. The three full misses ranged from 28.26 to 35.67 s.
GNU time reported 384 KiB peak RSS throughout, too coarse to resolve
differences. A roughly tenfold width increase cost about 106 times as
much for a two-edit miss. These synthetic workloads illustrate why
exhausting pairs remains expensive even when each branch solves for
six possible replacements together. The results cover one hidden layer,
integer arithmetic and at most two edits.
