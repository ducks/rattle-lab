"""Post-hoc test of early suites on the entire 17x17 horizon."""

import json
import subprocess

from solver.plateau import (
    BATCHES,
    GRID,
    SEARCH,
    SIDES,
    decode,
    encode,
    evaluate,
    mask,
    survives,
)


def accepted(w, row):
    for j in range(len(SIDES) - 1):
        suite = row[j]["tests"]
        if len(suite) == len(row[j + 1]["tests"]):
            if survives(w, [decode(c) for c in row[j]["rivals"]], len(suite)):
                return j, suite
            break
    return None


def main():
    for batch, path in BATCHES[1:]:
        rows = json.loads(path.read_text())
        for i, (w, row) in enumerate(zip(batch(), rows, strict=True)):
            signal = accepted(w, row)
            if not signal:
                continue
            j, ids = signal
            request = " ".join(map(str, [encode(w), len(ids), *ids]))
            result = subprocess.check_output(
                [SEARCH, "endpoint"], input=request, text=True
            ).strip()
            if result != "ok":
                d = mask([evaluate(w, *p) for p in GRID], decode(int(result)))
                if not d or any(d >> i & 1 for i in ids):
                    raise ValueError("invalid counterexample")
            print(batch.__name__, i, SIDES[j], len(ids), result, flush=True)


if __name__ == "__main__":
    main()
