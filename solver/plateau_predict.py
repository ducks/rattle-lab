"""Forecast the last change in offline teaching cost on nested grids."""

import random
from functools import cache
from itertools import combinations, product

from solver import grid_comparison as study
from solver.deep import evaluate

SIDES = tuple(range(3, 18, 2))
GRID = sorted(product(range(-8, 9), repeat=2), key=lambda p: max(map(abs, p)))


def targets():
    rng = random.Random(2026122505)
    return [[rng.randint(-1, 1) for _ in range(15)] for _ in range(24)]


def onset(counts):
    return max([0] + [i for i in range(1, len(counts)) if counts[i] != counts[i - 1]])


def simplest(masks):
    retained = []
    for d in sorted(set(masks) - {0}, key=lambda m: (m.bit_count(), m)):
        if not any(x & d == x for x in retained):
            retained.append(d)
    return retained


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask -= bit


def plan(conflicts):
    """Branch on a surviving rival. Discard tests dominated by another choice."""
    masks = {}
    for i, d in enumerate(conflicts):
        for j in bits(d):
            masks[j] = masks.get(j, 0) | (1 << i)

    @cache
    def solve(alive):
        if not alive:
            return ()
        d = conflicts[(alive & -alive).bit_length() - 1]
        choices = {alive & masks[j]: j for j in bits(d)}
        maximal = []
        for key in sorted(choices, key=int.bit_count, reverse=True):
            if not any(key & v == key for v in maximal):
                maximal.append(key)
        return min(((choices[v], *solve(alive ^ v)) for v in maximal), key=len)

    answer = solve((1 << len(conflicts)) - 1)
    solve.cache_clear()
    return list(answer)


def neighborhood(w, radius, edits):
    for ids in combinations(range(len(w)), edits):
        for changes in product(
            *(set(range(-radius, radius + 1)) - {w[i]} for i in ids)
        ):
            rival = w.copy()
            for i, v in zip(ids, changes, strict=True):
                rival[i] = v
            yield rival


def predict(w, radius, grids):
    points = grids[-1]
    labels = [evaluate(w, *p) for p in points]
    idx = {p: i for i, p in enumerate(points)}
    domains = [sum(1 << idx[p] for p in grid) for grid in grids]
    differences = []
    traces = []
    for edits in (1, 2):
        for v in neighborhood(w, radius, edits):
            differences.append(
                sum(
                    1 << j for j, p in enumerate(points) if evaluate(v, *p) != labels[j]
                )
            )
        traces.append(
            [len(plan(simplest(d & domain for d in differences))) for domain in domains]
        )
    return {"weights": w, "one": traces[0], "two": traces[1]}


def forecasts():
    grids = [GRID[: n * n] for n in SIDES]
    fresh = [predict(w, 1, grids) for w in targets()]
    controls = {}
    for kind, sides in [("block", range(3, 11)), ("center", [6, 8, 10])]:
        cases = [study.case(n, kind) for n in sides]
        controls[kind] = predict(cases[0][2], 3, [g for g, _, _ in cases])
    return {"fresh": fresh, "controls": controls}
