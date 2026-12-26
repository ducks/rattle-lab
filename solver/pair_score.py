"""Score frozen guesses with separate pair and suite-length objectives."""

import json
import subprocess
from functools import cache
from pathlib import Path
from statistics import mean

from solver.pair_predict import CHOICES, OLD, OUT, p
from solver.plateau_predict import plan

DATA = Path("solver/pair-scores.json")


def unpack(words):
    return sum(w << (64 * i) for i, w in enumerate(words))


def eligible(visible, hidden):
    # Minimal within the visible class is enough for suite savings.
    # Pair counts instead require global minimality.
    return [d for d in visible if not any(h & d == h for h in hidden)]


def pair_counts(ds):
    columns = [0] * 289
    for i, d in enumerate(ds):
        for j in p.bits(d):
            columns[j] |= 1 << i
    counts = [0] * 289
    for i, d in enumerate(ds):
        earlier = (1 << i) - 1
        for j in p.bits(d & OLD):
            earlier &= ~columns[j]
            if not earlier:
                break
        if earlier:
            for j in p.bits(d & ~OLD):
                counts[j] += (earlier & columns[j]).bit_count()
    return counts


def savings(visible):
    # For one outside point, retain exactly the rivals still missed.
    ordered = sorted(visible, key=lambda d: ((d & OLD).bit_count(), d))

    @cache
    def cover(used):
        ids = plan(used)
        return len(ids), sum(1 << i for i in ids)

    def cost(point, limit):
        used = ()
        for d in ordered:
            n, mask = cover(used)
            if n > limit:
                return n
            if not d & (mask | point):
                used += (d & OLD,)
        # A later cover may lose hits on earlier rivals. Recheck from scratch.
        while True:
            n, mask = cover(used)
            if n > limit:
                return n
            missing = next((d for d in ordered if not d & (mask | point)), None)
            if missing is None:
                return n
            used += (missing & OLD,)

    k = cost(0, 49)
    wins = [j for j in OUT if cost(1 << j, k - 2) <= k - 2]
    cover.cache_clear()
    return k, wins


def score(index, choice, layers):
    visible, hidden = ([unpack(x) for x in layer] for layer in layers)
    if (
        not visible
        or any(not d & OLD for d in visible)
        or any(not d or d & OLD for d in hidden)
    ):
        raise ValueError("bad discovery partition")
    pool = eligible(visible, hidden)
    counts = pair_counts(pool)
    peak = max(counts)
    k, wins = savings(visible)
    a, b = (choice[key]["point"] for key in ("pair", "single"))
    print(
        index,
        len(pool),
        peak,
        counts[a],
        counts[b],
        k,
        len(wins),
        a in wins,
        b in wins,
        flush=True,
    )
    return {
        "code": choice["code"],
        "sets": len(pool),
        "visible": len(visible),
        "hidden": len(hidden),
        "peak": peak,
        "counts": [counts[j] for j in OUT],
        "old_min": k,
        "savings": wins,
    }


def report(choices, lines):
    return [
        score(i, c, json.loads(line))
        for i, (c, line) in enumerate(zip(choices, lines, strict=True))
    ]


def summary(choices, rows):
    values = []
    saves = []
    for c, r in zip(choices, rows, strict=True):
        a, b = (c[key]["point"] for key in ("pair", "single"))
        if r["peak"]:
            x = r["counts"]
            values.append(tuple(z / r["peak"] for z in (x[a - 49], x[b - 49], mean(x))))
        wins = r["savings"]
        saves.append((a in wins, b in wins, len(wins) / 240))
    print("Pair opportunity", len(values))
    if values:
        print("Mean fractions", *[round(mean(col), 5) for col in zip(*values)])
        print("Optimal", *[col.count(1) for col in list(zip(*values))[:2]])
        for i in (1, 2):
            print(
                "W/T/L",
                *[
                    sum((v[0] > v[i]) - (v[0] < v[i]) == s for v in values)
                    for s in (1, 0, -1)
                ],
            )
    print("Savings possible", sum(z > 0 for _, _, z in saves))
    print("Savings totals", *[sum(col) for col in zip(*saves)])


if __name__ == "__main__":
    choices = json.loads(CHOICES.read_text())
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    rows = report(choices, lines)
    if rows != json.loads(DATA.read_text()):
        raise ValueError("score drift")
    summary(choices, rows)
