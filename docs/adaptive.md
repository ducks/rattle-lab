# Ask before changing a weight

In the [two-hidden-layer experiment](deep.md), forcing an edit could
break a network that already behaved correctly. This experiment lets
the solver keep the base and asks what evidence distinguishes the
remaining possibilities.

## Try a decision

From the lab root inside nix develop, start with the network in
solver/adaptive-example.json and no labels.

```sh
mkdir -p target
echo '{"base":[-3,0,2,0,0,0,1,0,-2,-1,0,2,1,1,0],"rows":[]}' >target/question.json
python3 -m solver.adaptive target/question.json
python3 -m solver.adaptive --check solver/adaptive-example.json
make solver-proof adaptive-proof
```

The first call asks about (−8,−8). Obtain the label from an independent
reference and append [x,y,label] to rows. Repeat with the same base.
For this example the answer is 2. The next question is (1,−8) with
answer 1. The second command uses both answers and returns a repair
changing index 0 from −3 to 1, with a checked project digest.

| Status | Meaning |
| --- | --- |
| query | Multiple behaviors remain. Ask for the requested label or abstain. |
| inconsistent | No candidate fits. Recheck the oracle and the edit assumption. |
| keep | The unchanged base fits and every survivor agrees on the grid. |
| repair | The base fails and every survivor agrees on the grid. Use the first signed edit in index and value order. |

Pass a trusted local JSON file with the 15 signed base weights and zero
to 289 distinct input rows. Bounds and ordering follow docs/deep.md.
The planner writes no weights. With --check a resolved result is printed
only after AnTT and antt-core replay succeed. A request for evidence or
a pending challenge carries no proof digest. An inconsistency can now be checked with --check. See [refusals](refusal.md).

## How it works

Assume truthful integer labels from a target represented by the unchanged
base or one of its 90 single-weight edits. For each option compute its
vector of 289 outputs. Group identical vectors, preferring the base.
After filtering by observed labels, score each grid point by the largest
number of distinct surviving vectors giving any single answer. Ask for
the point with the smallest score, breaking ties by ascending (x,y).

Two distinct vectors differ somewhere. That point strictly reduces
the worst surviving count. Previously observed points cannot split
the pool, so each question is new. One surviving vector identifies
behavior on this domain even if several weight arrays realize it.
The planner enumerates 91 × 289 network evaluations per fresh request.
It trades local computation for fewer external labels. There is no
claim of an optimal tree or a seven-label worst-case bound.

## Paired experiment

With BOOTSTRAPPED_ROOT set as in docs/toolchain.md run
`make solver-adaptive`. Compare target/adaptive.json with
solver/adaptive.json. To reuse an existing build run
`python3 -m solver.adaptive_trials`. The report includes the binary
digest, seed summaries, longest adaptive transcript and a hash of the
ordered trials. Rebuilding with a different binary can change its digest.

Seeds 411, 412 and 413 each generate 20 new networks per damage
position using solver/deep.py. Both policies start empty, receive
labels from the same signed target and stop only at one behavior.
Random sampling follows a seeded permutation without replacement.
The same six caps apply to both. Each cell counts resolved cases out
of 900. Remaining cases abstain. A lucky first guess earns no credit.

| Label cap | Adaptive | Random |
| ---: | ---: | ---: |
| 1 | 241 | 176 |
| 3 | 804 | 500 |
| 5 | 891 | 628 |
| 10 | 900 | 716 |
| 17 | 900 | 780 |
| 289 | 900 | 900 |

| Labels used to resolution | Mean | Median | 95th percentile | Max |
| --- | ---: | ---: | ---: | ---: |
| Adaptive | 2.159 | 2 | 4 | 7 |
| Random | 10.767 | 3 | 46 | 253 |

Adaptive used fewer labels in 573 trials, more in 111 and the same
number in 216. Both methods eventually chose identical representatives
in all 900 trials. All matched the target grid, 711 recovered the exact
weights and 145 kept the base. For each of the 755 changes we also ran
the Rattle deep command on both transcripts. All 1,510 returned the
expected first edit. The Rattle command requires an edit, so keep
decisions are outside that comparison.

## Proof boundary

Agreement.antt checks that a chosen network fits the supplied rows and
that every fitting write at each of 15 indices with each of seven values
matches it at every input. Identity writes include the unchanged base.
certificate.py constructs the choice by one legal write and emits a
closed equality for the shifted arithmetic of specs/Lib.antt. Two
negative controls require a type mismatch at result0. See adaptive.log.

For the previous regression, four behaviors survived 17 labels.
Querying (−8,5) returned −5 and querying (−8,4) returned −2.
Adaptive.antt and model.log record checks that agreement still failed
after the first answer and held after the second. The appropriate
decision was to keep the base. The separate unit test verifies that the
base itself matches the original target across the full grid.

These proofs concern concrete transcripts. The 900 trials are executable
comparisons. The Python planner, certificate generator, input encoding,
toolchain, native natural arithmetic and oracle remain trusted. Target
membership is an assumption. A target outside the class can mimic one
of its members on every queried point and still differ elsewhere.
There is no guarantee for noisy labels, trained networks, multiple edits
or inputs beyond this grid.
