"""Test a provisional one-edit behavior against a wider fault model."""

from itertools import combinations

from solver.deep import evaluate
from solver.scale import GRID


def pairs(base):
    for i, j in combinations(range(len(base)), 2):
        for a in range(-3, 4):
            if a == base[i]:
                continue
            for b in range(-3, 4):
                if b != base[j]:
                    w = base.copy()
                    w[i], w[j] = a, b
                    yield w


def challenges(base, rows, expected, guard):
    """Assume the provisional answer survives each question. Stop at a mismatch."""
    seen = {(x, y) for x, y, _ in rows}
    if guard == "grid":
        yield from (i for i, p in enumerate(GRID) if p not in seen)
        return
    if guard != "two":
        raise ValueError("unknown challenge policy")
    # Each tuple lists inputs that eliminate this two-edit alternative.
    conflicts = []
    for w in pairs(base):
        if all(evaluate(w, x, y) == z for x, y, z in reversed(rows)):
            different = tuple(
                i for i, (x, y) in enumerate(GRID) if evaluate(w, x, y) != expected[i]
            )
            if different:
                conflicts.append(different)
    while conflicts:
        scores = [0] * len(GRID)
        for diff in conflicts:
            for i in diff:
                scores[i] += 1
        best = scores.index(max(scores))
        yield best
        conflicts = [diff for diff in conflicts if best not in diff]
