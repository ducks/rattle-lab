"""Score the gated rule, its constituent rules and the fixed controls."""

import json
import subprocess
from fractions import Fraction
from pathlib import Path

from solver import group_score as study
from solver.switch_predict import DATA, branch

RESULTS = Path("solver/switch-results.json")


def panel(choices, rows):
    expected = [Fraction() for _ in range(5)]
    hits = [0] * 4
    calls = 0
    possible = 0
    for c, r in zip(choices, rows, strict=True):
        rule = branch(c["group"]["peak"])
        if c["code"] != r["code"] or c["branch"] != rule:
            raise ValueError("mismatched target or branch")
        calls += rule == "group"
        possible += bool(r["winning_ids"])
        baseline = study.rates(c, r)
        selected = baseline[study.RULES.index(rule)]
        for i, value in enumerate([selected, *baseline]):
            expected[i] += value
        for i, key in enumerate((rule, *study.RULES)):
            hits[i] += c[key]["point"] in r["winning_ids"]
    n = len(choices)
    mixed = (calls * expected[1] + (n - calls) * expected[3]) / n
    return [possible, calls, *expected, mixed, *hits]


def summary(choices, rows):
    if len(choices) != 48 or len(rows) != 48:
        raise ValueError("expected two full panels")
    a = panel(choices[:24], rows[:24])
    b = panel(choices[24:], rows[24:])
    for label, values in (
        ("A", a),
        ("B", b),
        ("Total", [x + y for x, y in zip(a, b, strict=True)]),
    ):
        print(label, "possible", values[0], "group calls", values[1])
        print(
            "Expected switch/group/pair/single/uniform/random routing",
            *[round(float(t), 5) for t in values[2:8]],
        )
        print("Frozen hits switch/group/pair/single", *values[8:])
    print("Consistent improvement", all(v[2] > max(v[3:7]) for v in (a, b)), flush=True)


def evaluate(choices):
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    print("Index, old minimum, successful points, group/pair/single hit")
    # The switch always inherits one of those choices, so the same suite replay covers it.
    rows = study.report(choices, lines)
    summary(choices, rows)
    return rows


if __name__ == "__main__":
    rows = evaluate(json.loads(DATA.read_text()))
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("switch score drift")
    study.replay(rows)
