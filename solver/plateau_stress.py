"""Third sample, excluding constant and previously seen behavior."""

import random

from solver.plateau_filter import fresh
from solver.plateau_predict import GRID, evaluate, targets


def stress():
    rng = random.Random(2026122507)
    seen = {tuple(evaluate(w, *p) for p in GRID) for w in targets() + fresh()}
    selected = []
    while len(selected) < 24:
        w = [rng.randint(-1, 1) for _ in range(15)]
        grid = tuple(evaluate(w, *p) for p in GRID)
        if len(set(grid)) > 1 and grid not in seen:
            selected.append(w)
            seen.add(grid)
    return selected
