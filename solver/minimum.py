"""Smallest sufficient subset of the frozen 24 answers, with rival witnesses."""

import json
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from solver.adaptive import outputs, validate_base
from solver.deep import evaluate
from solver.exhaustion import checker, payload, verdict
from solver.structure import alternative


@lru_cache(maxsize=32768)
def minimum_cover(conflicts):
    """Every rival must be contradicted at some selected position."""
    if not conflicts:
        return set()
    first = min(conflicts, key=len)
    return min(
        (
            {i} | minimum_cover(tuple(c for c in conflicts if i not in c))
            for i in sorted(first)
        ),
        key=len,
    )


def search(patch, rows):
    grid = outputs(patch)
    conflicts = []
    witnesses = []
    # Seed the search with rivals that differ in as few answers as possible.
    kept = list(range(len(rows)))
    for i in reversed(range(len(rows))):
        trial = [j for j in kept if j != i]
        rival = alternative(grid, [rows[j] for j in trial])
        if rival is None:
            kept = trial
        else:
            w = rival["alternative"]
            witnesses.append(w)
            conflicts.append(
                {j for j, (x, y, z) in enumerate(rows) if evaluate(w, x, y) != z}
            )
    while True:
        selected = sorted(minimum_cover(tuple(map(frozenset, conflicts))) or {0})
        rival = alternative(grid, [rows[i] for i in selected])
        if rival is None:
            return selected, witnesses
        w = rival["alternative"]
        conflict = {i for i, (x, y, z) in enumerate(rows) if evaluate(w, x, y) != z}
        if not conflict or conflict.intersection(selected):
            raise ValueError("invalid separation")
        witnesses.append(w)
        conflicts = [c for c in conflicts if not conflict <= c] + [conflict]


def check_lower_bound(rows, witnesses, size):
    """Independently enumerate all smaller sets of maximal size."""
    masks = [0] * len(rows)
    for j, w in enumerate(witnesses):
        validate_base(w)
        for i, (x, y, z) in enumerate(rows):
            if evaluate(w, x, y) != z:
                masks[i] |= 1 << j
    full = (1 << len(witnesses)) - 1
    if not full or any(
        not any(mask & (1 << j) for mask in masks) for j in range(len(witnesses))
    ):
        raise ValueError("rival agrees on every answer")
    tested = 0
    for subset in combinations(masks, size - 1):
        ruled_out = 0
        for mask in subset:
            ruled_out |= mask
        if ruled_out == full:
            raise ValueError("missing rival for smaller subset")
        tested += 1
    print("Smaller subsets checked at size", size - 1, tested)


def main():
    case = json.loads(Path("solver/exhaustion-example.json").read_text())
    rows = case["rows"]
    patch = case["base"].copy()
    patch[0] = -1
    if any(evaluate(patch, x, y) != z for x, y, z in rows):
        raise ValueError("patch disagrees with the full trace")
    grid = outputs(patch)
    essential = [
        i
        for i in range(len(rows))
        if alternative(grid, rows[:i] + rows[i + 1 :]) is not None
    ]
    print("Individually necessary zero-based indices", essential)
    selected, witnesses = search(patch, rows)
    if len(selected) != 10 or essential != [17, 18, 20, 21, 22, 23]:
        raise ValueError("frozen trace result changed")
    print("Selected zero-based indices", selected, "rivals", len(witnesses), flush=True)
    check_lower_bound(rows, witnesses, len(selected))
    with checker() as (binary, sha, proof):
        print(proof, sha)
        if not verdict(binary, payload(patch, [rows[i] for i in selected])):
            raise ValueError("independent checker found a rival")
    print("Sufficient")
    Path("target/minimum-case.json").write_text(
        json.dumps({"base": case["base"], "rows": [rows[i] for i in selected]})
    )
    Path("target/minimum.json").write_text(
        json.dumps({"selected": selected, "witnesses": witnesses})
    )


if __name__ == "__main__":
    main()
