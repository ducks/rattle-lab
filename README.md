# rattle-lab

A downstream research project for testing what a software migration can
prove. Start with binary search over arbitrary sorted inputs. Finish with
a checked, single-weight repair of an actual Ollo practice network.

**Evidence scope.** AnTT checked the six mathematical models and
antt-core replayed their terms. Rattle also accepted all six whole-program targets with proofs enabled.
Their binaries matched all 1,432 source observations. The function contracts
are checked. The unconfined printing harness is tested, and the connection
to the source oracles is empirical. This
unaudited preview is for trusted experiments only.

## Reproduce on x86-64 Linux

With Nix flakes enabled, from a fresh checkout:

```sh
nix develop
make setup
make check
python3 scripts/lab.py prove search
python3 scripts/lab.py prove patch
```

Alternatively run nix flake check --cores 3. For installations with
experimental features disabled, use
`nix --extra-experimental-features 'nix-command flakes' develop`.
The first invocation downloads the pinned dependencies and may build
the two AnTT checkers. No sibling checkout, Claux account or paid model
call is required. Use make help for individual gates.

## How the projects fit together

The flake consumes https://github.com/ducks/rewrite-in-rattle at
300d0bc6ae16853f44b4f51731daf72f05d1d17f and its locked nixpkgs.
The toolkit owns Tier 1, the migration CLI, ARF conventions, practices
and proof-manifest schema. This project owns only the advanced experiments.
Ollo supplied an offline practice fixture and a worker visibility guard.
See ollo/README.md for the exact revision and extraction procedure.

Inside the shell, inspect the methodology or start a fresh working copy:

```sh
rewrite-in-rattle --json tree
rewrite-in-rattle context rit-prove --with rit-repair
python3 scripts/workspace.py search /tmp/search-experiment
```

Use a new destination. Open its AGENTS.md or CLAUDE.md with a coding agent.
The script invokes the actual CLI, then overlays the lab evidence, ARF
slice and proposed port. It leaves the original example untouched.
For a plain kit without the overlay, use rewrite-in-rattle init directly.
The repository's .arf/roadmap.arf records implementation order. With the
optional ARF v2 CLI, run arf check --ready in this project.

## What to inspect

* examples/README.md gives the verification matrix and learning path.
* docs/feasibility.md records decisions before the ports.
* docs/research.md explains the experiments and their limitations.
* docs/toolchain.md covers trusted assumptions and compiler replay.
* Each examples/NAME/artifacts directory contains the contract, assessment
  of provability, trust assumptions, ledger, transcript and verification report.

Use make test for the source oracles, make proofs for the checked terms
and negative controls, and make audit for snapshot, manifest and workspace
checks. make plan invokes Bazel analysis and needs network access.
make compare requires the separate compiler described in docs/toolchain.md.
With it, make reject-patch restores the damaged bias in an isolated copy
and checks for an open return obligation. The ordinary make check gate
replays models and inspects recorded implementation evidence only.

## Maintaining evidence

Review changes against the frozen contract before editing a model. Run
make format and make lint for Python. Check the failing witness after a
mutation. To intentionally refresh transcripts after review, run
`python3 -B scripts/record.py`, inspect the results, update the reports
and ledgers manually, then run `python3 scripts/snapshot.py > evidence.sha256`
and make check. The snapshot detects drift in recorded files. It cannot
authenticate a malicious or mistaken replacement. No run promotes a status.

make release-check verifies a local research archive and its contents.
make release leaves it under target/ without publishing. VERSION and
CHANGELOG.md record the snapshot. Keep the previous archive and checksum
for rollback. make clean removes the generated package. CI uses trusted
main pushes or manual dispatch. MIT licensed, see LICENSE.

## Offline neural repair

[The paired feedback experiment](docs/feedback.md) compares visible tests
with an extra AnTT-checked counterexample. A deterministic search agent
solved the same 94 of 120 evaluation cases in both arms. Run make feedback
for the public example or make experiment with a sibling Ollo checkout for
the full 240 networks. These are bounded model checks. The six linked
migrations above have separate executable evidence.

[Ambiguous repairs](docs/ambiguity.md) expose only three visible rows.
On 50 ambiguous evaluation networks, rejection alone solved 26 and a
targeted counterexample solved 49. Plain and checked counterexamples
produced identical trajectories. Run make ambiguity-smoke or make ambiguity.

[Candidate-driven queries](docs/queries.md) let the agent choose inputs
without knowing which network is correct. With three initial rows and
at most two additional labels it identified all 50 ambiguous evaluation
targets before its only guess. Run make queries-smoke, make queries and
make query-branches to explore the limits of that result.

## Does the query strategy cover every candidate?

AnTT and core replay checked three-query behavioral recovery for all
2,844 candidate assignments across 97 ambiguous pools. The same first
two answers can hide distinct behaviors in one evaluation pool. The
proof covers the generated trees and bounded grid. Candidate enumeration
and the Python selector remain trusted. Read docs/sufficiency.md and
repair/Public.antt. Run make sufficiency-smoke or make sufficiency.

## Minimum query depth

Looking ahead one step reduces the worst case to two additional labels.
For 79 pools one is sufficient and necessary. For 18 pools every single
input leaves distinct behaviors indistinguishable, and two adaptive labels
suffice. See docs/depth.md for the proof scope. Run make depth-smoke for
the public certificate or make depth for all 2,844 candidate assignments.

## Direct repair synthesis

The inverse solver intersects integer constraints on one free weight
instead of listing complete candidate networks. All 240 specialized
repair programs passed AnTT and core replay. A separate one-query proof
covers every allowed hidden bias in the public fault family. Read
docs/inverse.md for the oracle and proof boundaries. Run make inverse-smoke
or make inverse with a sibling Ollo checkout.

## Search completeness

AnTT proves that the modeled one- and two-edit search finds a repair
whenever one fits the supplied observations. It also proves that the
counterexample loop terminates with a valid repair if one exists and
that a negative decision rules out every legal patch. See
docs/completeness.md for the normalized ReLU model and Python boundary.
Run make completeness for the proof or make completeness-suite for the
additional Ollo comparisons.

## Rattle repair executable

The standalone Rattle solver accepts 1 to 250 units (5 to 1,001 weights).
It searches one- and two-weight repairs and checks each returned patch
against the observations. Both the direct JSON and raw constraint interfaces matched
344 Python proposals over 240 Ollo networks. Rattle checks the in-memory
search and patch writes on return. AnTT proves that a successful patch
matches every supplied label and that a miss leaves the base unchanged.
The JSON interface has differential tests. See docs/solver.md for the
proof boundary and paired benchmarks. In the earlier 101-weight, 289-row full
two-edit miss, caching reduced median time from 1.124 s to 0.250 s on
the test host. Run make solver-scale for the 30 full misses or supply
BASELINE with the path to the old binary to include paired hit tests.

Run make solver-proof in the default Nix shell. With BOOTSTRAPPED_ROOT
configured, run make solver-compare, then try the binary without Python.

```sh
target/solver-build/bazel-bin/solver/solver repair solver/example.json
target/solver-build/bazel-bin/solver/solver repair solver/wide.json
```

The 101-weight demo uses 17 observations. Its two edits at indices 17 and
95 reduced mismatches on the full 289-point grid from 236 to zero. The
extra grid checks are experimental evidence for this fixture.

Run make solver-thousand to reproduce the 1,001-weight experiment.
On one synthetic network, 17 supplied labels led to recovery of both
damaged weights. Independent replay found 177 errors before repair and
zero afterward on the other 272 inputs. The proof covers supplied rows.
See docs/solver.md for the full-search costs and the 16-bit overflow control.

### Two hidden layers

Run make solver-deep for an independent 15-weight, one-edit experiment.
AnTT checks why the shallow interval search fails on this shape. Rattle
checks the evaluator and candidate test. The outer search matched the
signed oracle on 900 trials across 300 synthetic networks. With 17 labels
it recovered grid behavior in 220 of 235 visible faults, but forcing an
edit also broke 9 of 65 already equivalent networks. See docs/deep.md
for the checked counterexample, protocol and paired policy comparison.

### Adaptive verification

With up to one edit, ask for a distinguishing label until all remaining
networks agree on the grid. At five labels, adaptive queries resolved
891 of 900 fresh synthetic cases compared with 628 for random queries.
Unresolved cases abstain. See [the experiment](docs/adaptive.md) for
assumptions and the optional AnTT check of an individual decision.

```sh
python3 -m solver.adaptive --check solver/adaptive-example.json
```

### When no legal repair exists

The [refusal experiment](docs/refusal.md) challenges a one-edit decision
with two-edit alternatives. On 230 synthetic targets outside the repair
budget, the original policy made 87 wrong recommendations. The challenge
policy detected all 230, and AnTT checked each refusal. A three-edit
counterexample shows why the assumed fault bound matters. Use --guard
grid for complete coverage of the bounded input domain.

```sh
python3 -m solver.adaptive --guard two --check solver/refusal-example.json
```

### Unknown number of damaged weights

The [architecture guard](docs/structure.md) allows every weight in the
reference to differ while keeping a one-edit repair budget. In a paired
15-case pilot, planner questions resolved nine cases within 32 labels.
Random sampling resolved three. AnTT checks individual disagreement
witnesses and a special one-label uniqueness theorem. For checked acceptance an independent
[Rust checker verified with Verus](docs/exhaustion.md) establishes that
every fitting network in the architecture agrees across the grid.

```sh
make structure-test
python3 -m solver.adaptive --guard architecture --check solver/structure-example.json
```

To check a repair on x86-64 Linux with rustup and the lab Nix shell,
build the fast search above and run the independent proof replay.

```sh
rustup toolchain install 1.100.1 --profile minimal
make verus-setup exhaustion-test
python3 -m solver.adaptive --guard architecture --check solver/exhaustion-example.json
```

For the first pilot repair, [ten of the 24 answers suffice](docs/exhaustion.md#how-many-answers-matter).
Run `make minimum-test` in the same environment to reproduce the subset search.

[Planning questions from scratch](docs/questions.md) reduced this trial from
16 queries to 10. With the target known, nine is the smallest possible
set across the full grid. Run `make question-test` after Verus setup.

In a [ten-case feasibility run](docs/pilot.md), the frozen planner used
53 calls versus 80 on seven shared completions. It timed out three times.
The previous policy completed eight cases. Run `make pilot-test` to audit
the saved evidence or `make pilot` with the toolchains to repeat the run.

The [six-second hybrid](docs/hybrid.md) keeps a complete plan while
looking for a shorter one. On 100 fresh networks it reached proposals on
the same 78 cases as the previous policy with 147 fewer calls and more
CPU time. Run `make hybrid-test` for the saved comparison or `make hybrid`
to repeat the timed experiment with the toolchains.

In [30 fresh pairs](docs/deletion.md), stopping after deletion cost one
extra question overall and used 17% less planning CPU. [Single-point
counterexamples](docs/spikes.md) show why a 32-question budget could
never certify the constant targets in either comparison.

[Forecasting question-cap risk](docs/difficulty.md) flagged eight of
twelve cap hits on 60 fresh cases before asking the reference. Seven
warnings were false alarms. Run `make difficulty-test` to audit the
predictions and `make difficulty-pair` to check why even the same
damaged network can hide very different verification costs.

[Which questions are unavoidable?](docs/mandatory.md) Four of the
pilot's nine questions must appear in every sufficient set. In hybrid
case 82, one input is mandatory across all 91 possible originals within
one edit of the damaged copy. Run `make mandatory` after Verus setup
to replay the model checks and independent sufficiency checks.

[Reproducing Zamaraeva's Example 5](docs/threshold.md) illustrates the
difference between required tests and sufficient tests on a 4 by 4 grid.
Run `make threshold` to enumerate the example and replay the AnTT checks.

[Same answers, different tests](docs/grid-comparison.md) compares the
four-dot pattern and a diagonal across grids from 3×3 to 6×6. The 4×4
block takes seven tests with two cuts and all sixteen with bounded
ReLU rivals. Run `make grid-comparison` and, after Verus setup,
`make grid-exhaust` to replay both sides of the bounds.

[Can a bigger grid be easier to check?](docs/saturation.md) A fixed
diagonal needed 23 tests on 36 inputs and 16 on 100. A single 27-test
suite is optimal for the block on every intermediate domain between
two specified rectangles. Run `make saturation` and `make saturation-exhaust`.

[Forecasting when the test count stabilizes](docs/plateau.md) compares
nearby rivals with a rule that can abstain. In two follow-up batches
19 of 48 signals survived and all 19 suites carried over to 17×17.
Run `make plateau` and `make plateau-transfer` for the ternary checks.

[Seven tests still suffice. One has to move.](docs/interval.md)
Two networks agree on all 25 old inputs and disagree on just one of
the 49 inputs on the larger grid. AnTT checks the blind spot and seven disjoint rivals.
Exhaustive search finds the one swap that keeps this suite useful.
Run `make interval` and `make interval-swap`.

[When shrinking means replacing](docs/minimum-change.md) asks whether
ten suites could shrink by one through deletion alone. All ten needed
new questions. Run `make minimum-change` to replay the search and check
every cheaper edit against the recorded rivals.

[When one question catches two mistakes](docs/boundary.md) explains why
shrinking forces a move outside the original grid. Among 4,824 possible
starts across ten cases, hindsight saved one more question in total.
Run `make boundary` to check the rule and replay the two-rival example.

[Can we predict a useful question?](docs/pair-forecast.md) freezes
guesses from 450 neighbors before searching the ternary family. Two
rules each saved tests on eight of 24 targets. One case defeated the
pair metric on every successful point. Run `make pair-forecast`.

[When does the whole group help?](docs/group-forecast.md) compares
three rules on 48 fresh targets. The group rule led on frozen guesses
and trailed the pair rule after averaging ties. Run `make group-forecast`.

[When to trust the group forecast](docs/switch-forecast.md) tests a
switch on 48 fresh targets. It led on both panels after averaging ties.
The report includes a 24-to-seven example. Run `make switch-forecast`.

[How many tests can one question save?](docs/net-savings.md) scores
signed savings over 11,520 choices. Sampling led after averaging ties.
The frozen pair picks saved one more test. Run `make net-savings`.

[When should we leave the tests alone?](docs/abstention.md) tests an
optional purchase on 48 new targets. Skipping zero forecasts missed
real savings. Run `make abstention` to replay both outcomes.

[Can the predictor tell when it is wrong?](docs/disagreement.md)
tests a warning based on disagreement among 16 samples. Skipping
warnings cost six tests on the frozen picks. Run `make disagreement`.

[Do separate rivals expose losses?](docs/holdout.md) tests four
groups outside the local neighborhood. The majority rule missed all
seven frozen losses. Run `make holdout` to replay the panels and
the checked example where all twenty forecasts were zero.

[Can three-edit forecasts resolve local ties?](docs/tiebreak.md)
keeps the purchase fixed and chooses among tied proposals. It saved
1.23 additional tests across 96 targets after averaging over ties.
Run `make tiebreak` to replay the comparison and two checked switches.

[Replication on 192 fresh targets](docs/replication.md) found a
7.25-test gain from three-edit tie-breaking. Both panels stayed
positive after dropping their single largest gain. Run `make replication`.

[Should three-edit evidence override local winners?](docs/blend.md)
compares pooling twenty forecasts with the replicated tie-breaker.
Pooling lost 0.31 tests overall and improved only one panel.
Run `make blend` to replay both panels and two checked examples.

[When one more question saves a test](docs/forecasting.md) brings the
forecasting studies together. Run `make forecast-summary` for the
paired changes and descriptive bootstrap intervals.

[Can we repair a neural network without breaking what already works?](docs/controlled.md)
reports six bounded searches. In the Nix shell, run `make controlled-check`
to replay the searches and audit the recorded evidence. Run
`make controlled-proofs` to check all six models, replay core terms and
reject one false equality per model.

The frozen inputs and archive live in `controlled/`. With the pinned
compiler configured as in [the toolchain guide](docs/toolchain.md),
run `python3 -B -m controlled.baseline` followed by
`python3 -B -m controlled.run run` for a fresh run in `target/controlled/`.
Only CP-001 uses the linked patch harness. Without the compiler the
baseline records a blocked comparison. The archived results stay unchanged.
