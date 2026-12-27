"""Recompute paired means and fixed-seed target bootstrap intervals."""

import json
import random
from fractions import Fraction
from pathlib import Path
from statistics import quantiles

STUDIES = ("tiebreak", "replication", "blend")
OUTPUT = Path("docs/forecast-summary.json")


def paired(row, result):
    if row["code"] != result["code"]:
        raise ValueError("forecast target mismatch")

    def value(key):
        points = row[key]
        return Fraction(sum(result["gains"][j - 49] for j in points), len(points))

    return value("top"), value("tied")


def summarize(name):
    cs, rs = (
        json.loads(Path(f"solver/{name}-{kind}.json").read_text())
        for kind in ("choices", "results")
    )
    pairs = [paired(c, r) for c, r in zip(cs, rs, strict=True)]
    if len(pairs) != (96 if name == "tiebreak" else 192):
        raise ValueError("unexpected panel size")
    n = len(pairs) // 2
    diff = [float(b - a) for a, b in pairs]
    rng = random.Random(20261227)
    draws = [
        (sum(rng.choices(diff[:n], k=n)) + sum(rng.choices(diff[n:], k=n))) / (2 * n)
        for _ in range(20000)
    ]
    q = quantiles(draws, n=40, method="inclusive")
    return {
        "targets": 2 * n,
        "baseline": round(float(sum(a for a, b in pairs)), 5),
        "challenger": round(float(sum(b for a, b in pairs)), 5),
        "panel_changes": [round(sum(part), 5) for part in (diff[:n], diff[n:])],
        "change_per_target": round(sum(diff) / (2 * n), 5),
        "bootstrap_95": [round(q[0], 5), round(q[-1], 5)],
    }


def report():
    return {name: summarize(name) for name in STUDIES}


if __name__ == "__main__":
    results = report()
    if results != json.loads(OUTPUT.read_text()):
        raise ValueError("forecast summary drift")
    print(json.dumps(results, indent=2))
