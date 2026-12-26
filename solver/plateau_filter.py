"""A selective warning rule fitted on the first batch."""

import random

from solver.plateau_predict import GRID, bits, evaluate
from solver.saturation import minimum


def fresh():
    rng = random.Random(2026122506)
    return [[rng.randint(-1, 1) for _ in range(15)] for _ in range(24)]


def survives(target, rivals, cost):
    labels = [evaluate(target, *p) for p in GRID]
    conflicts = []
    for rival in rivals:
        d = sum(1 << i for i, p in enumerate(GRID) if evaluate(rival, *p) != labels[i])
        conflicts.append(list(bits(d)))
    return minimum(conflicts) == cost
