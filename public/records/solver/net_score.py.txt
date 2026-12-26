"""Compute exact paid-point costs and compare with precommitted decisions."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from functools import cache
from pathlib import Path

from solver.net_predict import DATA, OUT, RULES, choice
from solver.pair_score import OLD, plan, savings, unpack

RESULTS = Path("solver/net-results.json")


def curve(visible):
    """Solve against witnesses until the solution covers every visible rival."""
    if not visible or any(not d & OLD for d in visible):
        raise ValueError("invalid visible errors")
    ordered = sorted(visible, key=lambda d: ((d & OLD).bit_count(), d))

    @cache
    def solve(used):
        ids = plan(used)
        return ids, sum(1 << i for i in ids)

    def minimum(point):
        used = ()
        while True:
            ids, mask = solve(used)
            active = mask | point
            missing = next((d for d in ordered if not d & active), None)
            if missing is None:
                return ids
            used += (missing & OLD,)

    original = minimum(0)
    suites = [[j, *minimum(1 << j)] for j in OUT]
    solve.cache_clear()
    return original, suites


def report(choices, lines):
    rows = []
    for i, (c, line) in enumerate(zip(choices, lines, strict=True)):
        visible = [unpack(x) for x in json.loads(line)[0]]
        old, suites = curve(visible)
        gains = [len(old) - len(s) for s in suites]
        if savings(visible) != (
            len(old),
            [j for j, g in zip(OUT, gains, strict=True) if g > 0],
        ):
            raise ValueError("binary outcome drift")
        selected = {choice(c, key)["point"] for key in RULES}
        selected.add(OUT[gains.index(max(gains))])
        tests = [s for s in suites if s[0] in selected]
        rows.append({"code": c["code"], "old": old, "gains": gains, "suites": tests})
        print(
            i,
            len(old),
            max(gains),
            *(gains[choice(c, key)["point"] - 49] for key in RULES),
            flush=True,
        )
    return rows


def expected(c, r, key):
    if c["code"] != r["code"]:
        raise ValueError("mismatched targets")
    ids = OUT if key == "uniform" else choice(c, key)["top"]
    return Fraction(sum(r["gains"][j - 49] for j in ids), len(ids))


def summary(choices, rows):
    cases = list(zip(choices, rows, strict=True))
    if len(cases) != 48:
        raise ValueError("missing targets")
    largest = max(range(48), key=lambda i: max(rows[i]["gains"]))
    print("Greatest available saving at index", largest)
    wins = []
    for name, subset in (
        ("A", cases[:24]),
        ("B", cases[24:]),
        ("Total", cases),
        ("Omit largest", cases[:largest] + cases[largest + 1 :]),
    ):
        best = sum(max(r["gains"]) for _, r in subset)
        optional = sum(max(0, max(r["gains"])) for _, r in subset)
        print(
            name,
            "old",
            sum(len(r["old"]) for _, r in subset),
            "paid best",
            best,
            "optional best",
            optional,
        )
        print("rule expected gap frozen positive neutral negative")
        totals = []
        for key in (*RULES, "uniform"):
            total = sum(expected(c, r, key) for c, r in subset)
            totals.append(total)
            actual = []
            if key != "uniform":
                picks = [r["gains"][choice(c, key)["point"] - 49] for c, r in subset]
                actual = [
                    sum(picks),
                    sum(x > 0 for x in picks),
                    picks.count(0),
                    sum(x < 0 for x in picks),
                ]
            print(key, round(float(total), 5), round(float(best - total), 5), *actual)
        wins.append(totals[0] > max(0, *totals[1:]))
    print("Consistent improvement", all(wins[:2]), flush=True)


def replay(rows):
    requests = [
        " ".join(map(str, [r["code"], *suite])) for r in rows for suite in r["suites"]
    ]

    def batch(lines):
        out = subprocess.check_output(
            ["target/pair-layers", "replay"], input="\n".join(lines), text=True
        )
        if out.splitlines() != ["ok"] * len(lines):
            raise ValueError("incomplete replay")

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(batch, [requests[i::3] for i in range(3)]))
    print(len(requests), "unique selected and best suites checked against all vectors")


if __name__ == "__main__":
    choices = json.loads(DATA.read_text())
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    print("Index, old count, best, sample, switch, group, pair, single")
    rows = report(choices, lines)
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("net savings drift")
    summary(choices, rows)
    replay(rows)
