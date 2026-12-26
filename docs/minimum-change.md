# When shrinking means replacing

In ten cases an old suite still worked on the largest grid, and we knew
the minimum had fallen by one. **In zero of ten could we simply delete
one test.** Two cases needed one new question, six needed two and two
needed three. We changed the questions asked of the networks. All model
weights stayed fixed.

For example, stress case 6 went from six tests to five. Keep (1, −1),
(−3, 3), (−2, −3) and (3, −3). Drop (3, −1) and (3, 3), then ask
(5, −1). This works on the whole 17 × 17 grid. Each of the six possible
single deletions lets at least one incorrect network through.

## Results

We followed the [frozen protocol](minimum-change-protocol.md) on the
ten qualifying [interval](interval.md) rows. IDs are zero-based within
each batch. Baseline counts new inputs if we simply adopt the stored
final suite. Best counts new inputs after optimizing for reuse among
equally short suites. Queries exclude the separate baseline replay.

| Batch | ID | Size | Baseline | Best | Candidate queries |
|---|---:|---:|---:|---:|---:|
| Fresh | 2 | 6 → 5 | 3 | 3 | 11 |
| Fresh | 4 | 5 → 4 | 4 | 2 | 26 |
| Fresh | 6 | 6 → 5 | 3 | 3 | 5 |
| Fresh | 10 | 4 → 3 | 3 | 2 | 74 |
| Fresh | 18 | 5 → 4 | 4 | 2 | 6 |
| Fresh | 22 | 5 → 4 | 4 | 2 | 15 |
| Fresh | 23 | 4 → 3 | 3 | 2 | 61 |
| Stress | 6 | 6 → 5 | 4 | 1 | 2 |
| Stress | 19 | 4 → 3 | 3 | 2 | 69 |
| Stress | 23 | 4 → 3 | 3 | 1 | 4 |
| Total | | 49 → 39 | 34 | 20 | 273 |

These are per-case costs summed over the rows. A question reused across
networks is counted separately for each. The baseline solver had no
incentive to preserve old questions. Fourteen fewer new questions is a
comparison with those specific stored suites. No speedup was measured.

## How we checked

The [solver](../solver/minimum_change.py) starts with the final rival
networks from the previous study. Every sufficient suite must catch each
rival at least once. Search for the smallest set hitting those rivals,
breaking ties in favor of the least new input. Ask the Rust enumerator
whether any of the 3¹⁵ networks passes that set and gives a wrong answer
somewhere on the grid. If so, Python checks the counterexample and adds
the rival to the next round. All ten cases closed within the query cap.

An [independent enumeration of edits](../solver/minimum_audit.py)
checked every final-size choice with fewer additions. Across all ten
cases, each of the 1,618,309 cheaper choices missed a recorded rival.
This checks the lower bounds without using the optimizer. It shares
the Python evaluator, grid and rival records. The upper bounds depend
on the exhaustive Rust search. The original minimum sizes, parameter
encoding and model correspondence remain trusted. This is computational
evidence on selected previous cases. No new AnTT theorem or executable
verification is claimed.

Run `nix develop` then `make minimum-change` to check the frozen inputs,
replay the [records](../solver/minimum-change.json) and enumerate cheaper
edits. See the [replay log](../solver/minimum-change.log). The [unit controls](../scripts/test_minimum_change.py) compare
the optimizer with brute force for every family of nonempty differences
on three points and every starting set. Use `make plateau interval` to
rebuild confidence in the starting data.
