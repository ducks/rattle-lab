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
The build first requires the wrong-return mutation to fail at the run
return proof. It then restores the copied source and requires a successful
proof-enabled build before running any comparisons.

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
  and solver/Bridge.antt into a fresh AnTT project, consolidating imports.
  AnTT and antt-core with native nat check the connection to the earlier
  model. For correctly encoded rows whose shifted subtractions do not
  clip, encodingLaw proves membership equivalence. Starting with a fresh
  intersection, wireMiss proves reset after rejection and wireHit proves
  the final answer for a feasible branch even with an arbitrary suffix.
  The branch sequence and its complete coverage remain encoder obligations.
- The binary was exercised on 240 seed-410 networks. Python supplied the
  first three labels and then the first grid discrepancy after each miss.
  Both interfaces matched all 344 Python patches. Each final
  network matched the oracle at all 289 points. Three impossible problems
  returned no solution. The raw empty stream returned zero. The direct
  driver rejected 15 malformed requests and matched the oracle on a
  289-row impossible request with 13 weights. The deliberate return-zero
  mutation failed its return contract. Filtered command output and
  identities are in solver/model.log and solver/binary.log.

The closed proofs do not certify either encoder's derivation of coefficients,
JSON parsing, branch enumeration, patch reconstruction,
the feedback loop in the harness, file I/O or the compiler. Python's
comparison oracle is independent of the executable's interval search.
The research compiler, native arithmetic, operating system and build
tools remain trusted. No production guarantee is implied.
