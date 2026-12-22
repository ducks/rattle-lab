"""Trusted counterexample oracle and proof replay for the inverse solver."""

import argparse
import hashlib
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.inverse import solve
from repair.inverse_proof import program
from repair.proof import check
from repair.run import DIGEST, GRID, REV, benchmark, evaluate, visible


def synthesize(case):
    rows = visible(case)[:3]
    trace = []
    while len(rows) <= len(GRID):
        solution = solve(case["base"], case["edits"], rows)
        if any(forward(solution.patch, x, y) != label for x, y, label in rows):
            raise ValueError("proposal failed a known observation")
        _, witness, fresh = evaluate(case, solution.patch, rows)
        trace.append((solution, rows, witness))
        if witness is None:
            return trace
        if witness != fresh:
            raise ValueError("expected a new counterexample")
        rows = [*rows, (*witness[:2], witness[-1])]
    raise ValueError("grid exhausted")


def fixture():
    case = json.loads(Path("ollo/practice.json").read_text())
    case["visible"].sort(key=lambda r: r[2] != r[3])
    return case


def experiment(cases):
    digest = hashlib.sha256()
    results = defaultdict(Counter)
    hist = Counter()
    elapsed = 0
    synthesis = 0
    for case in cases:
        start = time.monotonic()
        trace = synthesize(case)
        synthesis += time.monotonic() - start
        source = program(case, trace)
        elapsed += check(source, header="")
        digest.update(source.encode())
        hist[len(trace) - 1] += 1
        n = len(case["base"])
        results[case["split"]].update(
            cases=1,
            guesses=len(trace),
            first=int(len(trace) == 1),
            branches=sum(s.branches for s, _, _ in trace),
            constraints=sum(s.constraints for s, _, _ in trace),
            legal_space=6 * n + (18 * n * (n - 1) if case["edits"] == 2 else 0),
        )
    return {
        "suite": DIGEST if len(cases) == 240 else "public fixture",
        "ollo": REV,
        "rattle": Path("repair/revision").read_text().strip(),
        "results": results,
        "counterexamples": hist,
        "proof_sha256": digest.hexdigest(),
        "synthesis_and_oracle_seconds": round(synthesis, 3),
        "checker_seconds": round(elapsed, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    case = fixture()
    trace = synthesize(case)
    # Claim the first visible fit already solves the whole grid.
    s, rows, w = trace[0]
    if w is None:
        raise ValueError("expected a failing first guess")
    check(program(case, [(s, rows, None)]), header="", reject=True)
    cases = benchmark(args.ollo) if args.ollo else [case]
    print(json.dumps(experiment(cases), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
