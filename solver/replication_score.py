"""Repeat the paired comparison and check sensitivity to one target."""

import argparse
import json
import subprocess
from pathlib import Path

from solver.replication_predict import DATA, SIZE, index, original
from solver.tiebreak_score import KEYS, OUT, curve, panel, savings, unpack, verify

RESULTS = Path("solver/replication-results.json")


def sensitivity(cases):
    changes = [panel([case], False)["delta"] for case in cases]
    largest = max(changes)
    return changes.index(largest), largest, sum(changes) - largest


def summary(cs, rs):
    cases = list(zip(cs, rs, strict=True))
    if len(cases) != SIZE * 2:
        raise ValueError("missing replication targets")
    batches = cases[:SIZE], cases[SIZE:]
    for frozen in (False, True):
        a, b = [panel(rows, frozen) for rows in batches]
        pooled = a.copy()
        pooled.update(b)
        print("Frozen" if frozen else "Tie average")
        print("panel", *KEYS)
        for name, t in (("A", a), ("B", b), ("pooled", pooled)):
            print(name, *(round(float(t[k]), 5) for k in KEYS))
        print("Both improved", min(a["delta"], b["delta"]) > 0)
    print("panel largest_row change remaining_delta")
    for k, rows in enumerate(batches):
        i, largest, rest = sensitivity(rows)
        print("AB"[k], k * SIZE + i, round(float(largest), 5), round(float(rest), 5))


def evaluate():
    cs = json.loads(DATA.read_text())
    for i, c in enumerate(cs):
        if original.select(index(i), c) != (c["tied"], c["pick"]):
            raise ValueError("replication tie-break drift")
    lines = subprocess.check_output(
        ["target/pair-layers"], input=" ".join(str(c["code"]) for c in cs), text=True
    ).splitlines()
    rows = []
    print("index local_count refined_count local_gain refined_gain")
    for i, (c, line) in enumerate(zip(cs, lines, strict=True)):
        ds = [unpack(x) for x in json.loads(line)[0]]
        old, suites = curve(ds)
        gains = [len(old) - len(s) for s in suites]
        if savings(ds) != (
            len(old),
            [j for j, g in zip(OUT, gains, strict=True) if g > 0],
        ):
            raise ValueError("binary oracle disagreement")
        a, b = c["point"], c["pick"]
        print(i, len(c["top"]), len(c["tied"]), gains[a - 49], gains[b - 49])
        rows.append(
            {
                "code": c["code"],
                "old": old,
                "gains": gains,
                "suites": [suites[j - 49] for j in sorted({a, b})],
            }
        )
    summary(cs, rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    rows = evaluate()
    if args.record:
        with RESULTS.open("x") as out:
            out.write("[\n" + ",\n".join(map(json.dumps, rows)) + "\n]\n")
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("replication result drift")
    verify(rows)
