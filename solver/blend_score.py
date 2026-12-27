"""Measure signed savings when the three-edit score can override a local lead."""

import argparse
import json
import subprocess
from collections import Counter
from fractions import Fraction
from pathlib import Path

from solver.blend_predict import DATA, SIZE, select
from solver.replication_score import sensitivity
from solver.tiebreak_score import KEYS, OUT, curve, panel, savings, unpack, verify

RESULTS = Path("solver/blend-results.json")


def departures(cases):
    t = Counter()
    for c, r in cases:
        best = max(c["local"])
        local = [j for j, v in zip(OUT, c["local"], strict=True) if v == best]
        gains = r["gains"]
        t["localOnly"] += Fraction(sum(gains[j - 49] for j in local), len(local))
        t["bestLocal"] += max(gains[j - 49] for j in local)
        outside = [j for j in c["tied"] if j not in local]
        t["outside"] += Fraction(len(outside), len(c["tied"]))
        t["canLeave"] += bool(outside)
        forced = len(outside) == len(c["tied"])
        t["mustLeave"] += forced
        t["forcedDelta" if forced else "otherDelta"] += panel([(c, r)], False)["delta"]
        t["frozenLeft"] += c["pick"] not in local
    return t


def summary(cs, rs):
    cases = list(zip(cs, rs, strict=True))
    if len(cases) != SIZE * 2:
        raise ValueError("missing blend targets")
    batches = cases[:SIZE], cases[SIZE:]
    for frozen in (False, True):
        print("Frozen" if frozen else "Tie average")
        print(
            "panel multiple narrowed wins ties losses baseline blend delta bestBaseline bestAny"
        )
        scores = [panel(rows, frozen) for rows in batches]
        for name, t in zip(
            ("A", "B", "pooled"), [*scores, panel(cases, frozen)], strict=True
        ):
            print(name, *(round(float(t[k]), 5) for k in KEYS))
        print("Both improved", all(t["delta"] > 0 for t in scores))
    for k, rows in enumerate(batches):
        i, largest, rest = sensitivity(rows)
        print(
            "AB"[k],
            "largest row",
            k * SIZE + i,
            "change",
            round(float(largest), 5),
            "remaining",
            round(float(rest), 5),
        )
        print("AB"[k], {key: round(float(v), 5) for key, v in departures(rows).items()})


def evaluate():
    cs = json.loads(DATA.read_text())
    for i, c in enumerate(cs):
        if any(c[k] != v for k, v in select(i, c["local"], c["far"]).items()):
            raise ValueError("blend decision drift")
    lines = subprocess.check_output(
        ["target/pair-layers"], input=" ".join(str(c["code"]) for c in cs), text=True
    ).splitlines()
    rows = []
    print("index baseline_count blend_count baseline_gain blend_gain")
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
        raise ValueError("blend result drift")
    verify(rows)
