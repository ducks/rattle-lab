"""Compare frozen rules and replay all distinct successful selections."""

import json
import subprocess
from fractions import Fraction
from pathlib import Path

from solver.group_predict import DATA, OLD, OUT, RULES
from solver.pair_score import savings, unpack
from solver.plateau_predict import plan

RESULTS = Path("solver/group-results.json")


def witness(ds, j, k):
    remaining = sorted(
        {d & OLD for d in ds if not d >> j & 1}, key=lambda d: (d.bit_count(), d)
    )
    used = []
    while True:
        kept = plan(used)
        mask = sum(1 << i for i in kept)
        missing = next((d for d in remaining if not d & mask), None)
        if missing is None:
            break
        used.append(missing)
    if len(kept) + 1 >= k:
        raise ValueError("claimed saving has no shorter witness")
    return [j, *kept]


def report(choices, lines):
    rows = []
    for i, (c, line) in enumerate(zip(choices, lines, strict=True)):
        visible = [unpack(x) for x in json.loads(line)[0]]
        if not visible or any(not d & OLD for d in visible):
            raise ValueError("invalid visible set")
        k, wins = savings(visible)
        chosen = [c[key]["point"] for key in RULES]
        suites = [witness(visible, j, k) for j in sorted(set(chosen) & set(wins))]
        print(i, k, len(wins), *(int(j in wins) for j in chosen), flush=True)
        rows.append(
            {"code": c["code"], "minimum": k, "winning_ids": wins, "suites": suites}
        )
    return rows


def rates(c, r):
    wins = set(r["winning_ids"])
    return [
        Fraction(len(set(c[key]["top"]) & wins), len(c[key]["top"])) for key in RULES
    ] + [Fraction(len(wins), len(OUT))]


def summary(choices, rows):
    if len(choices) != 48 or len(rows) != 48:
        raise ValueError("need both panels")
    for name, start, end in (("A", 0, 24), ("B", 24, 48), ("pooled", 0, 48)):
        cases = list(zip(choices[start:end], rows[start:end], strict=True))
        totals = [sum(col) for col in zip(*(rates(c, r) for c, r in cases))]
        actual = [
            sum(c[key]["point"] in r["winning_ids"] for c, r in cases) for key in RULES
        ]
        print(name, "possible", sum(bool(r["winning_ids"]) for _, r in cases))
        print(
            "Expected (group, pair, single, uniform)",
            *[round(float(t), 4) for t in totals],
        )
        print("Group beats all", totals[0] > max(totals[1:]))
        print("Frozen hits (group, pair, single)", *actual, flush=True)


def replay(rows):
    requests = [" ".join(map(str, [r["code"], *s])) for r in rows for s in r["suites"]]
    if requests:
        out = subprocess.check_output(
            ["target/pair-layers", "replay"], input="\n".join(requests), text=True
        )
        if out.splitlines() != ["ok"] * len(requests):
            raise ValueError("incomplete replay")
    print(len(requests), "distinct successful selections checked against all vectors")


if __name__ == "__main__":
    choices = json.loads(DATA.read_text())
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    print("Index, old minimum, successful points, group/pair/single hit")
    rows = report(choices, lines)
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("group results drift")
    summary(choices, rows)
    replay(rows)
