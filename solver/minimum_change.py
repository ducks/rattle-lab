"""Minimize additions among shortest endpoint suites by refining rival sets."""

import json
import subprocess
from functools import cache
from pathlib import Path

from solver import interval
from solver import plateau as p
from solver.plateau_predict import simplest

DATA = Path("solver/minimum-change.json")


def cover(conflicts, old):
    """Hit each rival. Equal coverage favors an old test, then smaller ID."""
    if 0 in conflicts:
        raise ValueError("indistinguishable rival")
    conflicts = simplest(conflicts)
    masks = {}
    for i, diff in enumerate(conflicts):
        for j in p.bits(diff):
            masks[j] = masks.get(j, 0) | (1 << i)

    @cache
    def solve(alive):
        if not alive:
            return 0, 0, ()
        first = conflicts[(alive & -alive).bit_length() - 1]
        choices = {}
        for j in p.bits(first):
            covered = masks[j] & alive
            choices[covered] = min(choices.get(covered, (2, 0)), (int(j not in old), j))
        results = []
        for covered, (price, j) in choices.items():
            n, cost, rest = solve(alive ^ covered)
            results.append((1 + n, price + cost, (j, *rest)))
        return min(results)

    answer = solve((1 << len(conflicts)) - 1)
    solve.cache_clear()
    return answer


def run_case(row, final):
    w = p.decode(row["target_code"])
    labels = [p.evaluate(w, *point) for point in p.GRID]
    old = set(row["tests"])
    k = row["counts"][-1]
    backup = final["tests"]

    def query(ids):
        if (
            len(ids) != k
            or len(set(ids)) != k
            or not all(0 <= i < len(p.GRID) for i in ids)
        ):
            raise ValueError("invalid suite")
        request = " ".join(map(str, [p.encode(w), k, *ids]))
        reply = subprocess.check_output(
            [p.SEARCH, "endpoint"], input=request, text=True
        )
        return interval.counterexample(w, ids, reply.strip())

    if query(backup) is not None:
        raise ValueError("invalid backup")
    conflicts = [p.mask(labels, p.decode(code)) for code in final["rivals"]]
    extra = []
    best = backup
    for attempts in range(1, 101):
        n, lower, ids = cover(conflicts, old)
        if n != k or lower > len(set(backup) - old):
            raise ValueError("contradictory cost")
        rival = query(ids)
        if rival is None:
            best = list(ids)
            break
        extra.append(rival)
        conflicts.append(p.mask(labels, p.decode(rival["code"])))
    result = {
        "batch": row["batch"],
        "index": row["index"],
        "target": row["target_code"],
        "old": sorted(old),
        "backup": backup,
        "baseline": len(set(backup) - old),
        "suite": best,
        "lower": lower,
        "upper": len(set(best) - old),
        "queries": attempts,
        "extra": extra,
    }
    print(
        row["batch"],
        row["index"],
        "baseline",
        result["baseline"],
        "bounds",
        lower,
        result["upper"],
        "queries",
        attempts,
        flush=True,
    )
    return result


def report():
    records = {b.__name__: json.loads(path.read_text()) for b, path in p.BATCHES[1:]}
    cases = [
        run_case(r, records[r["batch"]][r["index"]][-1])
        for r in json.loads(interval.DATA.read_text())
        if r["counterexample"] is None and r["counts"][-1] < len(r["tests"])
    ]
    if len(cases) != 10:
        raise ValueError("batch drift")
    return cases


if __name__ == "__main__":
    if report() != json.loads(DATA.read_text()):
        raise ValueError("minimum-change replay drift")
    print("Minimum-change records matched")
