# Which feedback resolves an ambiguous repair?

The original Ollo suite uniquely identifies a repair from twelve visible
observations. Here we disclose only a prefix of those rows. Keep the same
240 networks, order, budgets, integer bounds and 289-point specification.
This is a lab variant. It changes neither the pinned generator nor Ollo.

| Visible rows | Ambiguous practice / 120 | Ambiguous evaluation / 120 |
| ---: | ---: | ---: |
| 1 | 105 | 110 |
| 3 | 47 | 50 |
| 6 | 8 | 16 |
| 12 | 0 | 0 |

Enumerate all legal nonzero edits. Ambiguity means multiple parameter
arrays fit every disclosed row. Since the twelve-row solution must equal
the unique original target, every other fit differs on at least one grid
point. Even if all three rows happen to agree with the damaged network,
the task requires a repair.

## Three guesses on the three-row ambiguous subset

Every policy tries the lexicographically smallest remaining consistent
weight tuple, discards a rejected tuple and filters by any new label.
A full-grid oracle supplies the rejection bit to every policy. The next
row is the fourth then fifth original observation. The first mismatch
uses grid order, from (-8,-8) through (8,8). The checked policy waits
for AnTT and core replay before consuming that same witness. The lab
separately simulates the other policies and audits their decisions.
Equal-information histories must agree at every step or the run aborts.

| Feedback after rejection | Practice solved / 47 | Evaluation solved / 50 | Evaluation attempts |
| --- | ---: | ---: | ---: |
| Rejection alone | 31 | 26 | 115 |
| Next original row | 41 | 43 | 101 |
| First mismatch | 44 | 49 | 103 |
| Checked first mismatch | 44 | 49 | 103 |

Only 13 of 50 evaluation proposals were right on the first try, even
though all 50 passed their visible tests. A targeted label improved
repair success. Checking that same label supplied independent evidence
of the mismatch and had no additional effect on deterministic search.
These comparisons use a different policy and subset from docs/feedback.md.

## Exploratory follow-up after inspecting the misses

For each wrong proposal, consider every failing point. Reveal the one
whose correct value leaves the fewest surviving candidates, breaking
ties in grid order. This oracle-assisted strategy solved 50/50 evaluation
cases in 88 guesses and 47/47 practice cases in 76. The sole evaluation
miss under first mismatch had 8, 4 and 3 candidates before successive
guesses. The selected point reduced 8 to 1 immediately. In one practice
case the contrast was 145 → 130 → 125 versus 145 → 1.

This follow-up used the same data after inspecting results. It is
exploratory and requires the teacher to know the target across the grid.
It trades more oracle work for fewer guesses. The checker audits the
chosen mismatch and final agreement. It does not prove selection optimality.

## Evidence and replay

Run inside nix develop with a trusted Ollo checkout at the pinned revision
or a clone containing it. Compare the report with repair/ambiguity.json,
ignoring elapsed checker time.

```sh
make ambiguity-smoke
make ambiguity OLLO=../ollo
```

The smoke test reorders only an in-memory public practice fixture so that
unchanged outputs come first. It requires a successful checked repair.
Both targets require a diagnostic-specific rejection of a false full-grid
claim for a one-row fit. No fixture reordering enters the full experiment.

For each distinct proposal and witness per round, the lab checks exact
edit distance and either one mismatch with its values or agreement on
the entire grid. The digest covers the ordered generated AnTT sources
including each batch header. See docs/feedback.md for the signed encodings
and trust assumptions. Python owns candidate enumeration, labels, shape
and budget enforcement, selection and scoring. AnTT establishes bounded
model properties. No executable proof, LLM evaluation or generalization
to unseen networks follows from these results.
