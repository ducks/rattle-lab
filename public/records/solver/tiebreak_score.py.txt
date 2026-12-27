"""Paired signed savings for local ties and three-edit refinements."""

import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

from solver.abstain_score import verify_old
from solver.net_score import OUT, curve, replay, savings, unpack
from solver.tiebreak_predict import DATA, SIZE, select

RESULTS = Path("solver/tiebreak-results.json")
KEYS = (
    "multiple",
    "narrowed",
    "wins",
    "ties",
    "losses",
    "local",
    "refined",
    "delta",
    "bestLocal",
    "bestAny",
)


def panel(cases, frozen):
    t = Counter()
    for c, r in cases:
        if c["code"] != r["code"]:
            raise ValueError("target mismatch")

        def gain(points, gains=r["gains"]):
            return Fraction(sum(gains[j - 49] for j in points), len(points))

        a = gain([c["point"]] if frozen else c["top"])
        b = gain([c["pick"]] if frozen else c["tied"])
        t["multiple"] += len(c["top"]) > 1
        t["narrowed"] += len(c["top"]) > len(c["tied"])
        t["wins"] += b > a
        t["ties"] += b == a
        t["losses"] += b < a
        t["local"] += a
        t["refined"] += b
        t["delta"] += b - a
        t["bestLocal"] += max(r["gains"][j - 49] for j in c["top"])
        t["bestAny"] += max(r["gains"])
    return t


def summary(cs, rs):
    cases = list(zip(cs, rs, strict=True))
    if len(cases) != SIZE * 2:
        raise ValueError("missing targets")
    for frozen in (False, True):
        a, b = [panel(rows, frozen) for rows in (cases[:SIZE], cases[SIZE:])]
        pooled = a.copy()
        pooled.update(b)
        print("Frozen" if frozen else "Tie average")
        print("panel", *KEYS)
        for name, t in (("A", a), ("B", b), ("pooled", pooled)):
            print(name, *(round(float(t[k]), 5) for k in KEYS))
        print("Both improved", min(a["delta"], b["delta"]) > 0, flush=True)


def evaluate():
    cs = json.loads(DATA.read_text())
    for i, c in enumerate(cs):
        if select(i, c) != (c["tied"], c["pick"]):
            raise ValueError("tie-break drift")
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
        print(
            i, len(c["top"]), len(c["tied"]), gains[a - 49], gains[b - 49], flush=True
        )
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


def verify(rows):
    with ThreadPoolExecutor(4) as pool:
        checks = [pool.submit(verify_old, rows[i::3]) for i in range(3)]
        replay(rows)
        for check in checks:
            check.result()


if __name__ == "__main__":
    rows = evaluate()
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("tie-break results drift")
    verify(rows)
